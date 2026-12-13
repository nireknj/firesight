# FireSight

AI-Powered Wildfire Risk Prediction & Rothermel Spread Simulation for Uttarakhand, India.

## Problem & Users
- **Users:** Forest Fire Control Room operators at the Uttarakhand State Disaster Management Authority (USDMA) and State Forest Department.
- **Core Job:** Monitor pre-ignition wildfire risk at 100m resolution across Uttarakhand (8,624,700 cells), simulate 12-hour Rothermel Cellular Automata spread under live atmospheric conditions, inspect XGBoost TreeSHAP risk drivers, and coordinate crew & water-tanker dispatch.

## Verified Product Facts
- **Spatial Grid:** 3,885 × 2,220 cells at 100m resolution (`77.5°E – 81.0°E`, `29.5°N – 31.5°N`).
- **Data Sources:** NASA MODIS FIRMS (4,172,491 fire detection records, 2018–2024), ESA Sentinel-2 L2A (NDVI/NBR), USGS Landsat-8/9 Thermal IR (LST), NASA SRTM 30m DEM (elevation, slope, aspect), OpenWeatherMap / IMD atmospheric feeds, and OpenStreetMap road vectors (firebreaks).
- **ML Model:** XGBoost classifier with TreeSHAP explainability (AUC-ROC 0.8711, Recall 85.5%).
- **Physics Engine:** Rothermel-inspired cellular automata with elliptical wind-aligned spread, slope acceleration, and 3.0x crown-fire transition (>35°C in dense canopy).
- **API Endpoints (`api/main.py`):** `/api/health`, `/api/metrics`, `/api/predict`, `/api/simulate`, `/api/simulation/frames`, `/api/simulation/frame/{hour}`, `/api/simulation/metadata`, `/api/risk-map/image`.
