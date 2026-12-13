# FireSight

AI-Powered Wildfire Risk Prediction & Flame Spread Simulation for Uttarakhand, India.

## Problem

India lost 1.5 million hectares of forest to wildfires in 2024. Current systems detect fires AFTER they spread. FireSight predicts risk BEFORE ignition and simulates spread up to 12 hours ahead.

## Solution

Multi-modal AI system fusing:
- **MODIS FIRMS** (4.17M fire detection records, 2018-2024)
- **Sentinel-2** (vegetation indices: NDVI, NBR)
- **Landsat-8/9** (thermal infrared surface temperature)
- **SRTM DEM** (30m terrain: elevation, slope, aspect)
- **OpenWeatherMap** (wind, humidity, temperature)
- **OpenStreetMap** (road network for fire break detection)

## Tech Stack

- **ML**: XGBoost classifier with TreeSHAP explainability
- **Simulation**: Rothermel-inspired cellular automata with elliptical wind-aligned spread
- **Backend**: Python, FastAPI, Uvicorn, Rasterio, NumPy, Scikit-learn
- **Frontend**: React 18, Vite, Tailwind CSS v4, Leaflet, Recharts, Lucide Icons

## Quick Start

### 1. Environment & Python Pipeline
```bash
cp .env.example .env
pip install -r requirements.txt
```

Optional data/model pipeline scripts:
```bash
python scripts/build_fire_frequency_grid.py
python scripts/rebuild_feature_grid.py
python scripts/train_fire_risk_model.py
python scripts/run_fire_simulation.py
```

### 2. Run the API & Frontend
```bash
# Terminal 1: FastAPI backend (port 8000)
uvicorn api.main:app --reload --port 8000

# Terminal 2: React + Vite frontend (port 3000)
cd frontend
npm install
npm run dev
```

## Project Structure

```
scripts/
  build_fire_frequency_grid.py   # MODIS FIRMS -> 100m fire frequency grid
  rebuild_feature_grid.py         # Mosaic S2 + Landsat + SRTM + weather -> 11-channel features
  train_fire_risk_model.py        # XGBoost training + SHAP explainability
  run_fire_simulation.py          # Rothermel CA simulation engine
  create_visualization.py         # Static matplotlib dashboard
  create_dashboard.py             # Interactive HTML dashboard
  create_animation.py             # GIF animation + HTML viewer
  preprocess_sentinel2.py         # S2 uint8 normalization + NDVI/NBR
  preprocess_landsat.py           # Landsat reprojection + thermal conversion
  preprocess_srtm.py              # SRTM merge, crop, slope/aspect
  download_osm_roads.py           # OSM road network -> distance transform
data/
  raw/           # MODIS FIRMS CSV, OSM GeoJSON
  srtm/          # 12 SRTM DEM tiles
  sentinel2/raw/ # Sentinel-2 response.tiff files
  landsat/       # Landsat-8/9 scene directories
  processed/     # Reprojected rasters, indices
  features/      # 11-channel feature grid (100m)
  models/        # XGBoost model + risk map + SHAP plots
  simulation/    # Fire spread frames + metadata
  dashboard/     # HTML dashboard + animation frames
```

## Model Performance

| Metric | Value |
|--------|-------|
| AUC-ROC | 0.8533 |
| Precision (tuned threshold) | >60% |
| Recall | 0.88 |
| Top feature | elevation (63.6%) |
| SHAP explainability | Yes |

## Simulation

- Grid: 3885 x 2220 cells (100m resolution)
- Duration: 12 hours
- Physics: Rothermel spread rate + elliptical wind alignment + slope acceleration
- Output: Animated fire spread with GeoJSON export

## Configuration

Copy `.env.example` to `.env` and add your API keys:
```
OPENWEATHER_API_KEY=your_key
SH_CLIENT_ID=your_client_id
SH_CLIENT_SECRET=your_client_secret
OPENTOPOGRAPHY_API_KEY=your_key
```

## Team

Built for Smart India Hackathon 2026 - Problem Statement PS-16.
