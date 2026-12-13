"""
Create simulation GeoJSON frames for dashboard animation
- Converts numpy simulation frames to GeoJSON polygons
- Saves each hour as a separate GeoJSON file
- Creates a lightweight HTML dashboard that loads frames dynamically
"""
import os
import json
import numpy as np
import rasterio
from rasterio.transform import from_bounds

SIMULATION_DIR = r"C:\Users\Nirek Jaiswal\Desktop\Prac\data\simulation"
OUTPUT_DIR = r"C:\Users\Nirek Jaiswal\Desktop\Prac\data\dashboard"
os.makedirs(OUTPUT_DIR, exist_ok=True)

TARGET_BOUNDS = {
    'west': 77.5, 'east': 81.0,
    'south': 29.5, 'north': 31.5
}
GRID_SIZE_M = 100

def frame_to_geojson(frame, transform, hour):
    """Convert a binary fire frame to GeoJSON polygons."""
    from skimage import measure
    
    contours = measure.find_contours(frame.astype(float), 0.5)
    
    features = []
    for contour in contours:
        if len(contour) < 3:
            continue
        
        coords = []
        for point in contour:
            py, px = point
            lon = transform.c + px * transform.a
            lat = transform.f + py * (-transform.a)
            coords.append([lon, lat])
        
        if len(coords) >= 3:
            coords.append(coords[0])
            features.append({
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
    
    return {
        "type": "FeatureCollection",
        "features": features,
        "hour": hour,
        "total_cells": int(np.sum(frame))
    }

def main():
    print("=" * 60)
    print("SIMULATION GEOJSON EXPORT")
    print("=" * 60)
    
    sim_path = os.path.join(SIMULATION_DIR, "fire_spread_simulation.npy")
    if not os.path.exists(sim_path):
        print("[ERROR] Simulation not found")
        return
    
    simulation = np.load(sim_path)
    print(f"Loaded simulation: {len(simulation)} frames")
    
    pixel_size_deg = GRID_SIZE_M / 111000.0
    transform = rasterio.Affine(
        pixel_size_deg, 0, TARGET_BOUNDS['west'],
        0, -pixel_size_deg, TARGET_BOUNDS['north']
    )
    
    frames_dir = os.path.join(OUTPUT_DIR, "simulation_frames_geojson")
    os.makedirs(frames_dir, exist_ok=True)
    
    metadata = {
        "hours": [],
        "total_cells": [],
        "burned_km2": []
    }
    
    for hour, frame in enumerate(simulation):
        geojson = frame_to_geojson(frame, transform, hour)
        output_path = os.path.join(frames_dir, f"fire_{hour:02d}.json")
        with open(output_path, 'w') as f:
            json.dump(geojson, f)
        
        cells = int(np.sum(frame))
        km2 = round(cells * GRID_SIZE_M * GRID_SIZE_M / 1e6, 2)
        metadata["hours"].append(hour)
        metadata["total_cells"].append(cells)
        metadata["burned_km2"].append(km2)
        
        print(f"  Hour {hour:2d}: {cells:5d} cells, {km2:6.2f} km²")
    
    meta_path = os.path.join(OUTPUT_DIR, "simulation_metadata.json")
    with open(meta_path, 'w') as f:
        json.dump(metadata, f, indent=2)
    
    print(f"\nSaved {len(simulation)} GeoJSON frames to {frames_dir}")
    print(f"Saved metadata to {meta_path}")
    
    print("\n" + "=" * 60)
    print("GEOJSON EXPORT COMPLETE")
    print("=" * 60)

if __name__ == "__main__":
    main()
