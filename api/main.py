"""
FireSight API - FastAPI Backend
Endpoints:
  GET  /health, /api/health                    - Health check
  POST /predict, /api/predict                  - Predict fire risk for a grid
  POST /simulate, /api/simulate                - Run fire spread simulation
  GET  /metrics, /api/metrics                  - Model performance metrics
  GET  /simulation/frames, /api/simulation/frames
  GET  /simulation/frame/{hour}, /api/simulation/frame/{hour}
  GET  /simulation/metadata, /api/simulation/metadata
"""
import os
import sys
import numpy as np
import rasterio
from fastapi import FastAPI, HTTPException, APIRouter
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
import xgboost as xgb
import json
import glob
import math
import warnings
warnings.filterwarnings('ignore')

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scripts.run_fire_simulation import (
    calculate_directional_spread,
    is_fire_break,
    check_crown_fire_transition,
    load_risk_map,
    BASE_SPREAD_RATE,
    MAX_SPREAD_RATE,
    WIND_ALIGNMENT_BOOST,
    WIND_SUPPRESSION
)

app = FastAPI(
    title="FireSight API",
    description="AI-Powered Wildfire Risk Prediction & Spread Simulation",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

router = APIRouter()

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FEATURES_DIR = os.path.join(BASE_DIR, "data", "features")
MODELS_DIR = os.path.join(BASE_DIR, "data", "models")
SIMULATION_DIR = os.path.join(BASE_DIR, "data", "simulation")
DASHBOARD_DIR = os.path.join(BASE_DIR, "data", "dashboard")
os.makedirs(SIMULATION_DIR, exist_ok=True)
os.makedirs(DASHBOARD_DIR, exist_ok=True)

model = None
features = None
profile = None
risk_map = None
metrics = None

TARGET_BOUNDS = {
    'west': 77.5, 'east': 81.0,
    'south': 29.5, 'north': 31.5
}
GRID_SIZE_M = 100

class RiskRequest(BaseModel):
    bounds: Optional[dict] = None
    threshold: Optional[float] = 0.5

class SimulationRequest(BaseModel):
    ignition_lat: float
    ignition_lon: float
    duration_hours: int = 12
    wind_speed: float = 5.0
    wind_direction: float = 180.0
    humidity: float = 0.3
    temperature: float = 35.0

def load_model():
    global model, metrics
    model_path = os.path.join(MODELS_DIR, "xgboost_fire_risk.json")
    metrics_path = os.path.join(MODELS_DIR, "model_metrics.json")
    
    if os.path.exists(model_path):
        model = xgb.XGBClassifier()
        model.load_model(model_path)
        print(f"[OK] Model loaded: {model_path}")
    
    if os.path.exists(metrics_path):
        with open(metrics_path) as f:
            metrics = json.load(f)
        print(f"[OK] Metrics loaded: AUC={metrics.get('auc', 'N/A')}")

def load_features():
    global features, profile, risk_map
    feature_path = os.path.join(FEATURES_DIR, "uttarakhand_features_100m_v5.tif")
    
    if os.path.exists(feature_path):
        with rasterio.open(feature_path) as src:
            features = src.read()
            profile = src.profile
        print(f"[OK] Features loaded: {features.shape}")
    
    risk_map = load_risk_map()
    if risk_map is not None:
        print(f"[OK] Risk map loaded: {risk_map.shape}")

@app.on_event("startup")
async def startup_event():
    load_model()
    load_features()

def frame_to_geojson_poly(frame, pixel_size_deg, hour, ign_lat, ign_lon):
    """Convert binary fire frame to GeoJSON polygon features."""
    burning_coords = np.argwhere(frame == 1)
    if len(burning_coords) == 0:
        burning_coords = np.array([[int((TARGET_BOUNDS['north'] - ign_lat) / pixel_size_deg), int((ign_lon - TARGET_BOUNDS['west']) / pixel_size_deg)]])

    try:
        from skimage import measure
        contours = measure.find_contours(frame.astype(float), 0.5)
    except Exception:
        contours = []

    features_list = []
    
    if len(contours) > 0:
        for contour in contours:
            if len(contour) < 3:
                continue
            coords = []
            for point in contour:
                py, px = point
                lon = TARGET_BOUNDS['west'] + px * pixel_size_deg
                lat = TARGET_BOUNDS['north'] - py * pixel_size_deg
                coords.append([lon, lat])
            if len(coords) >= 3:
                coords.append(coords[0])
                features_list.append({
                    "type": "Feature",
                    "properties": {
                        "hour": hour,
                        "cells": int(np.sum(frame))
                    },
                    "geometry": {
                        "type": "Polygon",
                        "coordinates": [coords]
                    }
                })

    if len(features_list) == 0:
        # Fallback convex hull or bounding polygon around active fire cells
        min_y, min_x = np.min(burning_coords, axis=0)
        max_y, max_x = np.max(burning_coords, axis=0)
        
        west = TARGET_BOUNDS['west'] + max(0, min_x - 1) * pixel_size_deg
        east = TARGET_BOUNDS['west'] + (max_x + 1) * pixel_size_deg
        north = TARGET_BOUNDS['north'] - max(0, min_y - 1) * pixel_size_deg
        south = TARGET_BOUNDS['north'] - (max_y + 1) * pixel_size_deg

        poly_coords = [
            [west, north],
            [east, north],
            [east, south],
            [west, south],
            [west, north]
        ]

        features_list.append({
            "type": "Feature",
            "properties": {
                "hour": hour,
                "cells": int(np.sum(frame))
            },
            "geometry": {
                "type": "Polygon",
                "coordinates": [poly_coords]
            }
        })

    return {
        "type": "FeatureCollection",
        "features": features_list,
        "hour": hour,
        "total_cells": int(np.sum(frame))
    }

@router.get("/health")
@app.get("/health")
async def health():
    return {
        "status": "healthy",
        "model_loaded": model is not None,
        "features_loaded": features is not None
    }

@router.get("/metrics")
@app.get("/metrics")
async def get_metrics():
    if metrics is None:
        raise HTTPException(status_code=404, detail="Metrics not available")
    return metrics

@router.post("/predict")
@app.post("/predict")
async def predict_risk(request: RiskRequest):
    if model is None or features is None:
        raise HTTPException(status_code=500, detail="Model not loaded")
    
    height, width = features.shape[1], features.shape[2]
    feature_indices = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9]
    
    X_all = features[feature_indices, :, :].reshape(len(feature_indices), -1).T
    risk_proba = model.predict_proba(X_all)[:, 1]
    risk_map_result = risk_proba.reshape(height, width)
    
    high_risk_cells = int(np.sum(risk_map_result >= request.threshold))
    total_cells = risk_map_result.size
    mean_risk = float(risk_map_result.mean())
    
    bounds = request.bounds or TARGET_BOUNDS
    
    return {
        "risk_map_shape": [height, width],
        "total_cells": total_cells,
        "high_risk_cells": high_risk_cells,
        "high_risk_percentage": round(high_risk_cells / total_cells * 100, 2),
        "mean_risk": round(mean_risk, 4),
        "risk_range": [float(risk_map_result.min()), float(risk_map_result.max())],
        "bounds": bounds,
        "threshold_used": request.threshold
    }

@router.post("/simulate")
@app.post("/simulate")
async def run_simulation(request: SimulationRequest):
    if features is None:
        raise HTTPException(status_code=500, detail="Features not loaded")
    
    height, width = features.shape[1], features.shape[2]
    pixel_size_deg = GRID_SIZE_M / 111000.0
    
    grid_x = int((request.ignition_lon - TARGET_BOUNDS['west']) / pixel_size_deg)
    grid_y = int((TARGET_BOUNDS['north'] - request.ignition_lat) / pixel_size_deg)
    
    if not (0 <= grid_x < width and 0 <= grid_y < height):
        raise HTTPException(status_code=400, detail="Ignition point outside grid bounds")
    
    fire_state = np.zeros((height, width), dtype=np.uint8)
    crown_fire_state = np.zeros((height, width), dtype=np.uint8)
    fire_state[grid_y, grid_x] = 1
    
    if check_crown_fire_transition(features, grid_y, grid_x, request.temperature):
        crown_fire_state[grid_y, grid_x] = 1
    
    fire_frames = [fire_state.copy()]
    
    for hour in range(request.duration_hours):
        new_fire = np.zeros_like(fire_state)
        new_crown = np.zeros_like(crown_fire_state)
        burning = np.argwhere(fire_state == 1)
        
        for i, j in burning:
            is_crown = crown_fire_state[i, j] == 1
            spread_multiplier = 3.0 if is_crown else 1.0
            
            for di in [-1, 0, 1]:
                for dj in [-1, 0, 1]:
                    if di == 0 and dj == 0:
                        continue
                    ni, nj = i + di, j + dj
                    if 0 <= ni < height and 0 <= nj < width:
                        if fire_state[ni, nj] == 0:
                            if is_fire_break(features, ni, nj):
                                continue
                            
                            prob = calculate_directional_spread(
                                features, risk_map, i, j, di, dj,
                                request.wind_speed, request.wind_direction,
                                request.humidity, request.temperature
                            )
                            
                            prob = prob * spread_multiplier
                            
                            if np.random.random() < prob * 0.5:
                                new_fire[ni, nj] = 1
                                if check_crown_fire_transition(features, ni, nj, request.temperature):
                                    new_crown[ni, nj] = 1
        
        fire_state = np.maximum(fire_state, new_fire)
        crown_fire_state = np.maximum(crown_fire_state, new_crown)
        combined = np.maximum(fire_state, crown_fire_state)
        fire_frames.append(combined.copy())
    
    burned_cells = [int(np.sum(frame)) for frame in fire_frames]
    burned_km2 = [round(c * (GRID_SIZE_M ** 2) / 1e6, 4) for c in burned_cells]
    
    # Save frames to GeoJSON
    frames_dir = os.path.join(DASHBOARD_DIR, "simulation_frames_geojson")
    os.makedirs(frames_dir, exist_ok=True)
    hourly_geojson_list = []
    
    for h, frame in enumerate(fire_frames):
        gj = frame_to_geojson_poly(frame, pixel_size_deg, h, request.ignition_lat, request.ignition_lon)
        hourly_geojson_list.append(gj)
        with open(os.path.join(frames_dir, f"fire_{h:02d}.json"), "w") as f:
            json.dump(gj, f)
            
    # Save metadata
    meta = {
        "ignition_point": {"lat": request.ignition_lat, "lon": request.ignition_lon},
        "duration_hours": request.duration_hours,
        "hourly_burned_km2": burned_km2,
        "hourly_burned_cells": burned_cells,
        "wind_speed": request.wind_speed,
        "wind_direction": request.wind_direction,
        "temperature": request.temperature,
        "humidity": request.humidity
    }
    with open(os.path.join(SIMULATION_DIR, "simulation_metadata.json"), "w") as f:
        json.dump(meta, f)
    with open(os.path.join(DASHBOARD_DIR, "simulation_metadata.json"), "w") as f:
        json.dump(meta, f)

    return {
        "ignition_point": {"lat": request.ignition_lat, "lon": request.ignition_lon},
        "grid_coordinates": {"x": grid_x, "y": grid_y},
        "duration_hours": request.duration_hours,
        "burned_cells_by_hour": burned_cells,
        "burned_km2_by_hour": burned_km2,
        "final_burned_cells": burned_cells[-1],
        "final_burned_km2": burned_km2[-1],
        "frames_generated": len(fire_frames),
        "hourly_geojson": hourly_geojson_list
    }

@router.get("/risk-map/image")
@app.get("/risk-map/image")
async def get_risk_map_image():
    image_path = os.path.join(MODELS_DIR, "uttarakhand_fire_risk.png")
    if not os.path.exists(image_path):
        raise HTTPException(status_code=404, detail="Risk map image not found")
    return FileResponse(image_path, media_type="image/png")

@router.get("/simulation/frames")
@app.get("/simulation/frames")
async def list_simulation_frames():
    frames_dir = os.path.join(DASHBOARD_DIR, "simulation_frames_geojson")
    if not os.path.exists(frames_dir):
        raise HTTPException(status_code=404, detail="Simulation frames not found")
    files = sorted(glob.glob(os.path.join(frames_dir, "fire_*.json")))
    hours = []
    for f in files:
        basename = os.path.basename(f)
        try:
            hour = int(basename.replace("fire_", "").replace(".json", ""))
            hours.append(hour)
        except ValueError:
            continue
    return {"hours": hours, "count": len(hours)}

@router.get("/simulation/frame/{hour}")
@app.get("/simulation/frame/{hour}")
async def get_simulation_frame(hour: int):
    frame_path = os.path.join(DASHBOARD_DIR, "simulation_frames_geojson", f"fire_{hour:02d}.json")
    if not os.path.exists(frame_path):
        raise HTTPException(status_code=404, detail=f"Frame for hour {hour} not found")
    with open(frame_path, "r") as f:
        data = json.load(f)
    return JSONResponse(content=data)

@router.get("/simulation/metadata")
@app.get("/simulation/metadata")
async def get_simulation_metadata():
    meta_path = os.path.join(SIMULATION_DIR, "simulation_metadata.json")
    if not os.path.exists(meta_path):
        meta_path = os.path.join(DASHBOARD_DIR, "simulation_metadata.json")
    if not os.path.exists(meta_path):
        raise HTTPException(status_code=404, detail="Simulation metadata not found")
    with open(meta_path, "r") as f:
        data = json.load(f)
    return data

app.include_router(router, prefix="/api")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
