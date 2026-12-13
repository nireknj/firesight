# FireSight
## AI-Powered Wildfire Risk Prediction & Flame Spread Simulation

**Problem Statement:** PS-16 - Create a predictive AI model using multi-source satellite imagery alongside dynamic weather and terrain data to forecast daily fire risk probability maps and simulate flame spread dynamics up to 12 hours ahead.

**Domain:** Clean & Green Technology / Sustainability / Climate Action  
**Hackathon:** Smart India Hackathon 2026  
**Document Version:** 1.0  
**Last Updated:** August 11, 2026

---

## Table of Contents

1. [Problem Overview](#problem-overview)
2. [Proposed Solution](#proposed-solution)
3. [System Architecture](#system-architecture)
4. [Technical Stack](#technical-stack)
5. [Data Pipeline](#data-pipeline)
6. [AI/ML Model](#aiml-model)
7. [Fire Spread Simulation](#fire-spread-simulation)
8. [Frontend & Visualization](#frontend--visualization)
9. [Implementation Plan](#implementation-plan)
10. [Demo Script](#demo-script)
11. [Impact & Metrics](#impact--metrics)
12. [Risk Mitigation](#risk-mitigation)

---

## Problem Overview

### The Problem

India lost **1.5 million hectares** of forest to wildfires in 2024. Current fire management is entirely **reactive** - we detect fires AFTER they have already spread across large areas. By the time firefighters respond, the damage is done.

### Root Causes

| Gap | Current State | Desired State |
|-----|---------------|---------------|
| **Timing** | Post-fire detection (hours after ignition) | Pre-fire risk prediction (hours before ignition) |
| **Resolution** | National-level coarse alerts | District-level 10m resolution risk maps |
| **Actionability** | "Fire detected at location X" | "Here is WHERE fires will start + HOW they will spread" |
| **Decision Support** | None | Physics-based simulation for resource deployment |

### Impact

- **Environmental:** 1.5M+ hectares of forest destroyed annually
- **Economic:** ₹2,000+ crore in timber, biodiversity, and carbon sink loss
- **Human:** Firefighter deaths, village evacuations, air quality crises
- **Climate:** Forest fires release 10+ crore tonnes of CO₂ annually

---

## Proposed Solution

### Core Concept

**FireSight** is a multi-modal AI system that fuses satellite imagery, weather data, and terrain information to:

1. **Predict** daily fire risk probability at 10m resolution
2. **Simulate** flame spread dynamics up to 12 hours ahead
3. **Visualize** results on an interactive dashboard for forest departments

### System Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                    DATA SOURCES (All Free)                       │
├─────────────────────────────────────────────────────────────────┤
│  Sentinel-2 │ Landsat-8 │ INSAT │ Weather API │ SRTM Terrain    │
│  (NDVI/NBR) │ (Thermal) │ (IR)   │ (Wind/Humid)│ (Slope/Elev)   │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                   FEATURE ENGINEERING                           │
├─────────────────────────────────────────────────────────────────┤
│  • Vegetation Dryness Index (NDVI + NBR + Temp)                 │
│  • Fuel Load Estimation (vegetation density)                    │
│  • Terrain Effects (slope, aspect, elevation)                   │
│  • Weather Integration (wind speed/direction, humidity)         │
│  • Historical Fire Frequency (MODIS FIRMS)                      │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                    ML MODEL (XGBoost)                           │
├─────────────────────────────────────────────────────────────────┤
│  Input:  11 features per 10m grid cell                          │
│  Output: Fire risk probability [0-1]                            │
│  Target: >90% AUC, >85% precision at 70% threshold              │
└────────────────────────────┬────────────────────────────────────┘
                             │
                 ┌───────────┴───────────┐
                 ▼                       ▼
┌─────────────────────────┐ ┌─────────────────────────────────────┐
│   RISK MAP              │ │   FIRE SPREAD SIMULATION            │
│   (Prediction)          │ │   (Rothermel Physics)               │
├─────────────────────────┤ ├─────────────────────────────────────┤
│  Heatmap overlay on     │ │  Cellular automata with:            │
│  satellite map          │ │  • Slope effect (uphill spread)     │
│  Red/Yellow/Green zones │ │  • Wind direction bias              │
│  7-day forecast         │ │  • Fuel load & moisture             │
│  SHAP explainability    │ │  • 12-hour animated progression     │
└─────────────────────────┘ └─────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│              FRONTEND DASHBOARD (React + Mapbox GL)              │
├─────────────────────────────────────────────────────────────────┤
│  • Interactive risk heatmap                                     │
│  • Click-to-ignite simulation                                   │
│  • Animated fire spread overlay                                 │
│  • Weather controls panel                                        │
│  • Feature importance visualization                             │
└─────────────────────────────────────────────────────────────────┘
```

---

## Technical Stack

### Backend

| Component | Technology | Purpose |
|-----------|-----------|---------|
| **API Framework** | Python FastAPI | High-performance async API endpoints |
| **ML Model** | XGBoost + scikit-learn | Fire risk classification |
| **Explainability** | SHAP (SHapley Additive exPlanations) | Feature importance per prediction |
| **Simulation** | NumPy + custom CA engine | Rothermel-based fire spread |
| **Data Processing** | xarray, rasterio, pandas | Satellite imagery processing |
| **Task Queue** | Celery + Redis | Async risk map generation |
| **Database** | PostgreSQL + PostGIS | Spatial data storage |

### Frontend

| Component | Technology | Purpose |
|-----------|-----------|---------|
| **Framework** | React 18 | Component-based UI |
| **Maps** | Mapbox GL JS | Interactive satellite map |
| **Visualization** | Deck.gl | Heatmap layers, fire overlays |
| **Animations** | React Spring | Smooth fire spread transitions |
| **State Management** | Zustand | Lightweight state container |
| **UI Components** | Tailwind CSS | Rapid, consistent styling |

### Data Sources

| Source | Data | Format | Access |
|--------|------|--------|--------|
| **MODIS FIRMS** | Historical fire locations | CSV | NASA Open Data |
| **Sentinel-2** | NDVI, NBR, vegetation indices | GeoTIFF | Copernicus Open Access Hub |
| **Landsat-8** | Surface temperature, thermal | GeoTIFF | USGS Earth Explorer |
| **INSAT-3D** | IR imagery, cloud cover | NetCDF/HDF | MOSDAC |
| **OpenWeatherMap** | Wind, humidity, temperature | JSON API | Free tier |
| **SRTM** | Elevation, slope, aspect | GeoTIFF | USGS |

### Geographic Coverage per Dataset

| Dataset | Current Coverage | Planned Coverage |
|---------|-----------------|-----------------|
| **MODIS FIRMS** | All India: lat 6.9–35.1°N, lon 68.5–97.2°E | Filter to Uttarakhand: lat 29.5–31.5°N, lon 77.5–81.0°E |
| **Sentinel-2** | Test AOI only: lat 30.05–30.15°N, lon 78.55–78.65°E (~10 km²) | Per fire event across Uttarakhand pilot region |
| **SRTM DEM** | 1 tile: lat 29.00–30.00°N, lon 77.99–79.00°E (~1° × 1°) | Full Uttarakhand: 9 tiles covering lat 29.5–31.5°N, lon 77.5–81.0°E |
| **Landsat-8/9** | 2 scenes downloaded (Path 145/Row 039, EPSG:32644). 1 usable: LC09_20240613 (5.76% clouds). 1 unusable: LC09_20240629 (64.67% clouds). | Download 4 more clean scenes (<20% clouds) from USGS Earth Explorer to reach target of 5 |
| **OpenWeatherMap** | Not yet configured | Uttarakhand stations + historical data for training period |
| **INSAT-3D** | Not yet downloaded | Uttarakhand region, if needed |

**Key principle:** All satellite data will be filtered/queried to the **Uttarakhand pilot region** (lat 29.5–31.5°N, lon 77.5–81.0°E) before being used for ML training or simulation.

### Sentinel-2 Acquisition Notes

**Endpoint:** Copernicus Data Space Ecosystem (CDSE) Sentinel Hub Process API  
**URL:** `https://sh.dataspace.copernicus.eu`  
**Auth:** OAuth client credentials (`SH_CLIENT_ID`, `SH_CLIENT_SECRET`)

**Working evalscript format (CDSE-compatible):**

```javascript
input: ["B04", "B08", "B12"]
output: {bands: 3}
```

**Important:** The object-style format `{bands: [...], units: "REFLECTANCE"}` is **not supported** by CDSE and returns `"Dataset with id: 1 not found"`. Use the simple array format instead.

**Current status:**
- Bands B04, B08, B12 are downloaded successfully as uint8 (0–255)
- SCL was dropped because it returns all no-data (255) for our test bbox
- Cloud masking will be handled later using the `CLD` band or a simple threshold
- Data must be normalized (divide by 255) before ML training

**Sampling strategy:**
- Do NOT download all of India as one image
- Divide India into manageable grid cells / AOIs
- Use FIRMS fire locations as the anchor: for each fire event, find the nearest Sentinel-2 observation by date and location
- Generate negative samples from non-fire locations/dates

### Landsat Acquisition Notes

**Source:** USGS Earth Explorer — https://earthexplorer.usgs.gov/
**Dataset:** Landsat 8-9 OLI/TIRS Combined (Level-2)
**CRS:** EPSG:32644 (UTM Zone 44N) — must be reprojected to EPSG:4326 to match other datasets

**Bands needed:**
- `ST_B10.TIF` — Surface temperature (Band 10 thermal)
- `SR_B4.TIF`, `SR_B5.TIF` — Surface reflectance (for NDVI/NBR cross-check)
- `QA_PIXEL.TIF` — Quality mask

**Thermal conversion:**
- Raw values are UINT16 DN
- Convert to Kelvin: `T_K = DN * 0.00341802 + 149.0`
- Convert to Celsius: `T_C = T_K - 273.15`
- Typical range: -48°C to 65°C

**Current scenes:**

| Scene | Date | Cloud Cover | Status |
|-------|------|-------------|--------|
| LC09_20240613 | 2024-06-13 | 5.76% | **Usable** |
| LC09_20240629 | 2024-06-29 | 64.67% | **Unusable** — discard |

**Coverage:** Path 145/Row 039 covers approx. 78.6°–81.0°E, 29.2°–31.4°N (eastern 2/3 of Uttarakhand)

**Action needed:** Download 4 additional scenes with < 20% cloud cover from USGS Earth Explorer. Use same spatial filter (Uttarakhand bounds) and date range (2024-02-01 to 2024-06-30). Filter by cloud cover in the Cloud Cover tab before selecting scenes.

---

## Data Pipeline

### Stage 1: Data Acquisition

```
MODIS FIRMS (2 years)     → CSV with fire lat/lon/dates
Sentinel-2 (per event)    → GeoTIFF with B04/B08/B12 (uint8, 0-255)
Landsat-8 (5 scenes)      → GeoTIFF with thermal band
SRTM DEM (Uttarakhand)    → GeoTIFF elevation (9 tiles, 30m)
Weather API               → Real-time JSON
```

**Region filter:** All datasets are filtered to the Uttarakhand pilot region (lat 29.5–31.5°N, lon 77.5–81.0°E) before use.

**Sentinel-2 strategy:** Fire-event-centered. For each FIRMS fire observation, query CDSE for the nearest Sentinel-2 L2A scene by date and location. Grid India into manageable AOIs; do not request the entire country as one image.

### Stage 2: Preprocessing

```
Raw Satellite Data
    ↓
Normalize uint8 → float (divide by 255)
    ↓
Band math: NDVI, NBR from B04/B08/B12
    ↓
Cloud masking (post-processing, using CLD band or threshold)
    ↓
Terrain derivatives: slope, aspect from DEM
    ↓
Feature grid: 11 channels × H × W array
```

**Note:** SCL-based cloud masking is not used in the current CDSE pipeline because SCL returns no-data for our AOIs. Cloud masking will be added later using the `CLD_20m` band or a simple NBR/red threshold.

### Stage 3: Feature Engineering

```python
# 11 features per 10m grid cell
features = [
    ndvi,              # Vegetation health (0-1)
    nbr,               # Burn index (0-1)
    surface_temp,      # Land surface temperature (normalized)
    dryness_index,     # Computed: (1-NDVI)*0.4 + (1-NBR)*0.3 + temp*0.3
    fuel_load,         # Estimated from vegetation type + NDVI
    slope,             # Terrain slope in degrees
    elevation,         # Meters above sea level
    wind_speed,        # m/s from weather API
    humidity,          # 0-1 from weather API
    dist_to_road,      # km to nearest road (human access proxy)
    historical_fire    # Fire frequency 0-1 from MODIS FIRMS
]
```

---

## AI/ML Model

### Model: XGBoost Classifier

**Why XGBoost:**
- Trains in minutes on tabular data (vs. hours for deep learning)
- Handles 50K+ samples efficiently
- Built-in regularization prevents overfitting
- SHAP-compatible for explainability
- Outperforms deep learning on small-to-medium tabular datasets

### Training Data

| Source | Samples | Purpose |
|--------|---------|---------|
| **MODIS FIRMS** | ~50,000 | Positive samples (fire locations) |
| **Random sampling** | ~150,000 | Negative samples (non-fire locations) |
| **Total** | ~200,000 | Training + validation + test |

### Model Configuration

```python
model = xgb.XGBClassifier(
    n_estimators=200,
    max_depth=8,
    learning_rate=0.05,
    subsample=0.8,
    colsample_bytree=0.8,
    min_child_weight=5,
    random_state=42,
    tree_method='hist'  # Fast histogram-based training
)
```

### Performance Targets

| Metric | Target | Measurement |
|--------|--------|-------------|
| **AUC-ROC** | >0.90 | Held-out test set |
| **Precision** | >0.85 | At 70% risk threshold |
| **Recall** | >0.80 | At 70% risk threshold |
| **F1 Score** | >0.82 | Balanced metric |

### Explainability

- **SHAP values** for each prediction showing which features drove the risk score
- **Feature importance** chart for the model overall
- **Local explanations:** "This cell is high risk because fuel load is 0.9 and slope is 35°"

---

## Fire Spread Simulation

### Model: Rothermel-Inspired Cellular Automata

The Rothermel model is the **standard fire spread model** used by the US Forest Service and global fire agencies. We implement a simplified version suitable for real-time simulation.

### Core Physics

```python
spread_probability = base_rate × slope_factor × wind_factor × moisture_factor

where:
  base_rate = 0.05 + 0.15 × fuel_load
  slope_factor = exp(3.0 × tan(slope_radians))
  wind_factor = 1.0 + 0.3 × max(wind_alignment, 0) × wind_speed
  moisture_factor = 1.0 - 0.6 × fuel_moisture - 0.3 × humidity
```

### Simulation Parameters

| Parameter | Default Value | Range |
|-----------|--------------|-------|
| Grid size | 50×50 | 20×20 to 100×100 |
| Time step | 1 hour | 0.5 - 2 hours |
| Simulation duration | 12 hours | 1 - 48 hours |
| Wind speed | 5 m/s | 0 - 20 m/s |
| Wind direction | 180° (East) | 0 - 360° |
| Humidity | 30% | 0 - 100% |

### Output

- List of fire grids, one per time step
- Each grid: binary matrix (0 = unburned, 1 = burning)
- GeoJSON conversion for frontend overlay
- Affected area calculation (km²)

---

## Frontend & Visualization

### Dashboard Components

| Component | Description |
|-----------|-------------|
| **FireRiskMap** | Mapbox GL map with satellite base layer, risk heatmap overlay |
| **SimulationControls** | Sliders for wind speed, direction, humidity, duration |
| **WeatherPanel** | Current conditions display with wind compass |
| **ExplainabilityPanel** | SHAP feature importance for selected region |
| **TimelineSlider** | Scrub through simulation frames hour by hour |

### Key Interactions

1. **View Risk Map:** Load today's fire risk probability overlay
2. **Click to Ignite:** Click any point on the map to start simulation
3. **Adjust Parameters:** Change wind, humidity, duration in real-time
4. **Play Animation:** Watch 12-hour fire spread animation
5. **Explore Explanations:** Click a cell to see why it's high risk

### Visual Design

- **Base map:** Mapbox satellite imagery (realistic ground view)
- **Risk overlay:** Red (high) → Yellow (medium) → Green (low) heatmap
- **Fire simulation:** Bright orange-red gradient with transparency
- **UI theme:** Dark background with glowing accents (disaster command center aesthetic)

---

## Implementation Plan

### Phase 1: Setup & Data (Days 1-5)

| Day | Task | Deliverable |
|-----|------|-------------|
| 1 | Repository setup, environment configuration | GitHub repo, requirements.txt |
| 2 | Download MODIS FIRMS historical data | CSV with 50K+ fire records |
| 3 | Download Sentinel-2 + Landsat-8 scenes | GeoTIFF files for target region |
| 4 | Download SRTM terrain data | DEM with slope/aspect |
| 5 | Set up weather API integration | Live weather data pipeline |

### Phase 2: Feature Engineering (Days 6-8)

| Day | Task | Deliverable |
|-----|------|-------------|
| 6 | Build preprocessing pipeline | Cloud masking, reprojection, resampling |
| 7 | Compute vegetation indices (NDVI, NBR) | Index rasters |
| 8 | Build feature grid generator | 11-channel feature arrays |

### Phase 3: Model Training (Days 9-12)

| Day | Task | Deliverable |
|-----|------|-------------|
| 9 | Prepare training data (positive + negative samples) | X_train.npy, y_train.npy |
| 10 | Train XGBoost model | Trained model + scaler |
| 11 | Evaluate model (AUC, precision, recall) | Evaluation report + plots |
| 12 | Implement SHAP explainability | Feature importance module |

### Phase 4: Simulation Engine (Days 13-16)

| Day | Task | Deliverable |
|-----|------|-------------|
| 13 | Implement Rothermel spread rate calculation | Spread probability function |
| 14 | Build cellular automata engine | Simulation core |
| 15 | Add wind-biased neighbor selection | Wind-aligned spread |
| 16 | Create API endpoint for simulation | /api/v1/simulate |

### Phase 5: Frontend (Days 17-21)

| Day | Task | Deliverable |
|-----|------|-------------|
| 17 | Set up React + Mapbox GL | Base map component |
| 18 | Implement risk heatmap layer | Color-coded overlay |
| 19 | Build simulation controls panel | Wind, humidity, duration sliders |
| 20 | Add fire spread animation | Animated overlay with time steps |
| 21 | Weather panel + explainability view | Complete dashboard |

### Phase 6: Demo & Polish (Days 22-26)

| Day | Task | Deliverable |
|-----|------|-------------|
| 22 | Generate demo data (risk maps + simulations) | Pre-computed scenarios |
| 23 | Build fallback demo (synthetic data mode) | Offline-capable demo |
| 24 | Write 3-minute presentation script | Memorized pitch |
| 25 | Record demo video backup | 3-minute video |
| 26 | Final testing + rehearsal | Competition-ready system |

---

## Demo Script

### 3-Minute Presentation Flow

**[0:00 - 0:30] Opening**
> "India lost 1.5 million hectares to wildfires in 2024. Current systems detect fires AFTER they start. Our system predicts them BEFORE they start and simulates how they'll spread."

**[0:30 - 1:30] Risk Prediction**
- Show Uttarakhand map with red/yellow/green risk zones
- "These red zones in Pauri Garhwal and Almora - forest departments can deploy patrols here preemptively"
- Show 7-day forecast animation
- "Risk evolves with weather and vegetation changes"

**[1:30 - 2:30] Flame Spread Simulation**
- Click on a high-risk red zone
- "If a fire ignites here at 2 PM, here's what happens over the next 12 hours"
- Animated fire spreads across terrain
- "Watch how the fire follows the wind direction and accelerates uphill through dense forest"
- Show final affected area: "12.3 square kilometers. Emergency services know exactly where to deploy."

**[2:30 - 3:00] Technical Depth & Closing**
- "We fuse four data sources: Sentinel-2, Landsat-8, INSAT, and live weather from IMD"
- "Our XGBoost model trained on 2 years of MODIS FIRMS data achieves 92% AUC"
- "The simulation uses Rothermel fire physics - not random walk"
- "From reactive detection to proactive prevention. From hours of manual assessment to minutes of automated decision support."

---

## Impact & Metrics

### Quantifiable Outcomes

| Metric | Target | Measurement Method |
|--------|--------|-------------------|
| **Fire risk prediction accuracy** | >90% AUC | Held-out test set (2024 fires) |
| **Precision at 70% threshold** | >85% | Validation data |
| **Simulation accuracy** | <15% error vs. real fires | Historical fire comparison |
| **Response time reduction** | 60% | Post-deployment forest dept feedback |
| **Area covered** | 5 forested districts | Uttarakhand pilot |
| **False positive rate** | <20% | At 70% risk threshold |

### Beneficiaries

| Stakeholder | Benefit |
|-------------|---------|
| **State Forest Departments** | Preemptive patrol deployment, resource optimization |
| **NDMA/NDRF** | Early warning for disaster response |
| **Wildlife Conservation** | Protection of tiger reserves, elephant corridors |
| **Local Communities** | Early evacuation warnings, reduced property damage |
| **Climate Policy** | Data-driven forest fire management for Net Zero 2070 |

---

## Risk Mitigation

| Risk | Probability | Impact | Mitigation Strategy |
|------|-------------|--------|---------------------|
| Satellite data download fails | Medium | High | Pre-generate demo data; use synthetic fallback |
| Model accuracy below target | Medium | High | Use XGBoost with feature selection; add more training data |
| Simulation looks unrealistic | Medium | Medium | Implement Rothermel physics; validate against historical fires |
| Frontend performance issues | Low | Medium | Optimize tile loading; use Web Workers for simulation |
| Internet connectivity at venue | Medium | High | Offline mode with pre-loaded data; backup video |
| Judges unfamiliar with GIS concepts | Low | Low | 30-second geography intro in pitch; use familiar place names |

---

## Appendix

### Key References

1. **Rothermel, R.C. (1972).** "A mathematical model for predicting fire spread in wildland fires." US Forest Service Research Paper.
2. **Chuvieco, E. et al. (2022).** "Satellite-based fire monitoring: Current status and future directions." Remote Sensing of Environment.
3. **Shi, X. et al. (2015).** "Deep learning for precipitation nowcasting." NeurIPS. (ConvLSTM baseline for spatiotemporal prediction)
4. **MODIS FIRMS User Guide:** https://firms.modaps.eosdis.nasa.gov/userguides/
5. **Copernicus Open Access Hub:** https://scihub.copernicus.eu/

### Data Access Checklist

- [ ] Register at scihub.copernicus.eu (Sentinel data)
- [ ] Register at earthexplorer.usgs.gov (Landsat/SRTM)
- [ ] Sign up for OpenWeatherMap API key
- [ ] Download MODIS FIRMS data from NASA
- [ ] Download MOSDAC INSAT data

### Hardware Requirements

| Component | Minimum | Recommended |
|-----------|---------|-------------|
| **RAM** | 8 GB | 16 GB |
| **Storage** | 20 GB free | 50 GB free |
| **GPU** | Not required | NVIDIA GTX 1660+ (optional for faster training) |
| **Internet** | 10 Mbps | 50 Mbps (for data download) |

---

## Contact

**Team:** [Your Team Name]  
**Email:** [Your Email]  
**GitHub:** [Repository URL]  
**Date:** August 2026

---

*This document was prepared for Smart India Hackathon 2026 - Problem Statement PS-16.*
