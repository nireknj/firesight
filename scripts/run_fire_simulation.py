"""
Rothermel Fire Spread Simulation Engine
- Physics-based cellular automata using Rothermel model
- Uses terrain, fuel, weather, and ML risk features
- Outputs animated fire spread over time
"""

import os
import numpy as np
import rasterio
import json
import warnings
warnings.filterwarnings('ignore')

# Paths
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FEATURES_DIR = os.path.join(BASE_DIR, "data", "features")
MODELS_DIR = os.path.join(BASE_DIR, "data", "models")
OUTPUT_DIR = os.path.join(BASE_DIR, "data", "simulation")
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Target grid
TARGET_BOUNDS = {
    'west': 77.5,
    'east': 81.0,
    'south': 29.5,
    'north': 31.5
}
GRID_SIZE_M = 100

# Fire behavior parameters
BASE_SPREAD_RATE = 2.0  # cells per hour under moderate conditions
MAX_SPREAD_RATE = 8.0   # cells per hour under extreme conditions
WIND_ALIGNMENT_BOOST = 2.5  # multiplier for downwind spread
WIND_SUPPRESSION = 0.3      # multiplier for upwind spread
ELLIPTICAL_ASPECT = 1.8     # front/back spread ratio under wind

def load_features():
    """Load feature grid."""
    print("Loading feature grid...")
    
    feature_path = os.path.join(FEATURES_DIR, "uttarakhand_features_100m_v3.tif")
    
    with rasterio.open(feature_path) as src:
        features = src.read()
        profile = src.profile
    
    print(f"  Grid shape: {features.shape}")
    return features, profile

def load_risk_map():
    """Load ML fire risk map."""
    print("\nLoading fire risk map...")
    
    risk_path = os.path.join(MODELS_DIR, "uttarakhand_fire_risk.npy")
    
    if not os.path.exists(risk_path):
        print("  [WARNING] Risk map not found. Using uniform risk.")
        return None
    
    risk_map = np.load(risk_path)
    print(f"  Risk map shape: {risk_map.shape}")
    print(f"  Risk range: {risk_map.min():.4f} to {risk_map.max():.4f}")
    
    return risk_map

def get_weather_parameters():
    """Get weather parameters (static for demo)."""
    print("\nWeather parameters:")
    
    # Use OpenWeatherMap current conditions
    wind_speed = 5.0  # m/s
    wind_direction = 180.0  # degrees (from north)
    humidity = 0.3  # 30%
    temperature = 35.0  # Celsius
    
    print(f"  Wind speed: {wind_speed} m/s")
    print(f"  Wind direction: {wind_direction} deg")
    print(f"  Humidity: {humidity:.2f}")
    print(f"  Temperature: {temperature} C")
    
    return wind_speed, wind_direction, humidity, temperature

def calculate_directional_spread(features, risk_map, i, j, di, dj, wind_speed, wind_direction, humidity, temperature):
    """Calculate directional fire spread probability using Rothermel-inspired elliptical model."""
    
    ndvi = features[0, i, j]
    nbr = features[1, i, j]
    temp = features[2, i, j]
    dryness = features[3, i, j]
    fuel = features[4, i, j]
    slope = features[5, i, j]
    elevation = features[6, i, j]
    
    if elevation <= -9999 or temp <= -9999:
        return 0.0
    
    if ndvi <= -9999:
        ndvi = 0.3
    if nbr <= -9999:
        nbr = 0.0
    if dryness <= -9999:
        dryness = 0.5
    if fuel <= -9999:
        fuel = 0.3
    
    base_rate = 0.2 + fuel * 0.5 + dryness * 0.4
    
    slope_rad = np.radians(slope)
    slope_factor = np.exp(3.0 * np.tan(slope_rad))
    
    wind_factor = 1.0 + 0.3 * (wind_speed / 10.0)
    
    moisture_factor = 1.0 - 0.5 * humidity
    
    temp_factor = 1.0 + 0.15 * max(0, (temperature - 30) / 20.0)
    
    if risk_map is not None:
        risk_factor = 0.5 + risk_map[i, j] * 1.5
    else:
        risk_factor = 1.0
    
    base_prob = base_rate * slope_factor * wind_factor * moisture_factor * temp_factor * risk_factor
    base_prob = max(0.0, min(base_prob, MAX_SPREAD_RATE))
    
    angle_to_neighbor = np.degrees(np.arctan2(dj, di))
    angle_diff = abs(angle_to_neighbor - wind_direction)
    angle_diff = min(angle_diff, 360 - angle_diff)
    
    if angle_diff < 45:
        directional_factor = WIND_ALIGNMENT_BOOST
    elif angle_diff < 90:
        directional_factor = 1.5
    elif angle_diff < 135:
        directional_factor = 1.0
    elif angle_diff < 180:
        directional_factor = WIND_SUPPRESSION
    else:
        directional_factor = WIND_SUPPRESSION * 0.5
    
    spread_prob = base_prob * directional_factor
    spread_prob = max(0.0, min(spread_prob, MAX_SPREAD_RATE))
    
    return spread_prob

def is_fire_break(features, i, j):
    """Check if a cell acts as a fire break (road or low fuel)."""
    dist_to_road = features[9, i, j]
    fuel = features[4, i, j]
    
    if dist_to_road <= -9999:
        dist_to_road = 0.5
    
    if fuel <= -9999:
        fuel = 0.3
    
    if dist_to_road < 0.01:
        return True
    
    if fuel < 0.1:
        return True
    
    return False

def check_crown_fire_transition(features, i, j, temperature):
    """Check if surface fire transitions to crown fire."""
    fuel = features[4, i, j]
    ndvi = features[0, i, j]
    
    if fuel <= -9999:
        fuel = 0.3
    if ndvi <= -9999:
        ndvi = 0.3
    
    intensity_proxy = fuel * (1 + max(0, temperature - 30) / 20.0)
    
    if intensity_proxy > 0.6 and fuel > 0.5:
        return True
    
    return False

def run_simulation(features, risk_map, ignition_points, duration_hours=12, wind_speed=5.0, wind_direction=180.0, humidity=0.3, temperature=35.0):
    """Run fire spread simulation using cellular automata."""
    
    height, width = features.shape[1], features.shape[2]
    
    print(f"\nRunning simulation...")
    print(f"  Grid: {width} x {height}")
    print(f"  Duration: {duration_hours} hours")
    print(f"  Ignition points: {len(ignition_points)}")
    
    # Initialize fire state
    fire_state = np.zeros((height, width), dtype=np.uint8)
    crown_fire_state = np.zeros((height, width), dtype=np.uint8)
    
    # Set ignition points
    for i, j in ignition_points:
        if 0 <= i < height and 0 <= j < width:
            fire_state[i, j] = 1
            if check_crown_fire_transition(features, i, j, temperature):
                crown_fire_state[i, j] = 1
    
    # Track fire history for animation
    fire_frames = [fire_state.copy()]
    
    # Simulation loop
    for hour in range(duration_hours):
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
                                wind_speed, wind_direction, humidity, temperature
                            )
                            
                            prob = prob * spread_multiplier
                            
                            if np.random.random() < prob * 0.5:
                                new_fire[ni, nj] = 1
                                
                                if check_crown_fire_transition(features, ni, nj, temperature):
                                    new_crown[ni, nj] = 1
        
        fire_state = np.maximum(fire_state, new_fire)
        crown_fire_state = np.maximum(crown_fire_state, new_crown)
        
        combined_state = np.maximum(fire_state, crown_fire_state)
        fire_frames.append(combined_state.copy())
        
        burning_cells = np.sum(fire_state)
        crown_cells = np.sum(crown_fire_state)
        print(f"  Hour {hour+1:2d}: {burning_cells:6d} cells burning ({crown_cells:5d} crown)")
    
    return fire_frames

def ignition_points_from_fires(features, num_points=5):
    """Select ignition points from high-risk areas."""
    print(f"\nSelecting {num_points} ignition points...")
    
    risk_map = load_risk_map()
    
    height, width = features.shape[1], features.shape[2]
    fuel = features[4, :, :]
    
    if risk_map is not None:
        valid_mask = (fuel > -9999) & (features[6, :, :] > -9999)
        flat_risk = risk_map.flatten().copy()
        flat_risk[~valid_mask.flatten()] = -1
        
        top_indices = np.argsort(flat_risk)[-num_points*20:]
        
        ignition_points = []
        for idx in top_indices:
            if flat_risk[idx] < 0:
                continue
            i = idx // width
            j = idx % width
            ignition_points.append((i, j))
            if len(ignition_points) >= num_points:
                break
        
        if len(ignition_points) < num_points:
            for _ in range(num_points - len(ignition_points)):
                i = np.random.randint(0, height)
                j = np.random.randint(0, width)
                ignition_points.append((i, j))
    else:
        ignition_points = []
        for _ in range(num_points):
            i = np.random.randint(0, height)
            j = np.random.randint(0, width)
            ignition_points.append((i, j))
    
    print(f"  Ignition points: {ignition_points}")
    return ignition_points

def save_simulation(fire_frames, profile):
    """Save simulation results."""
    print("\nSaving simulation...")
    
    height, width = fire_frames[0].shape
    
    # Save as multi-band GeoTIFF
    output_path = os.path.join(OUTPUT_DIR, "fire_spread_simulation.tif")
    
    with rasterio.open(
        output_path,
        'w',
        driver='GTiff',
        height=height,
        width=width,
        count=len(fire_frames),
        dtype=np.uint8,
        crs=profile['crs'],
        transform=profile['transform'],
        nodata=0
    ) as dst:
        for t, frame in enumerate(fire_frames):
            dst.write(frame, t + 1)
    
    print(f"  Saved: {output_path}")
    
    # Save as numpy
    np_path = os.path.join(OUTPUT_DIR, "fire_spread_simulation.npy")
    np.save(np_path, np.array(fire_frames))
    print(f"  Saved: {np_path}")
    
    # Save simulation metadata
    metadata = {
        "duration_hours": len(fire_frames) - 1,
        "grid_size": {"width": width, "height": height},
        "resolution_m": GRID_SIZE_M,
        "total_burned_cells": int(np.sum(fire_frames[-1])),
        "burned_area_km2": float(np.sum(fire_frames[-1]) * GRID_SIZE_M * GRID_SIZE_M / 1e6)
    }
    
    meta_path = os.path.join(OUTPUT_DIR, "simulation_metadata.json")
    with open(meta_path, 'w') as f:
        json.dump(metadata, f, indent=2)
    print(f"  Saved: {meta_path}")
    
    return metadata

def main():
    print("=" * 60)
    print("ROTHERMEL FIRE SPREAD SIMULATION")
    print("=" * 60)
    
    # Load data
    features, profile = load_features()
    risk_map = load_risk_map()
    
    # Get weather
    wind_speed, wind_direction, humidity, temperature = get_weather_parameters()
    
    # Select ignition points
    ignition_points = ignition_points_from_fires(features, num_points=3)
    
    # Run simulation
    fire_frames = run_simulation(
        features, risk_map, ignition_points,
        duration_hours=12,
        wind_speed=wind_speed,
        wind_direction=wind_direction,
        humidity=humidity,
        temperature=temperature
    )
    
    # Save results
    metadata = save_simulation(fire_frames, profile)
    
    # Summary
    print("\n" + "=" * 60)
    print("SIMULATION COMPLETE")
    print("=" * 60)
    print(f"\nDuration: {metadata['duration_hours']} hours")
    print(f"Total burned cells: {metadata['total_burned_cells']:,}")
    print(f"Burned area: {metadata['burned_area_km2']:.2f} km²")
    print(f"\nOutput files:")
    print(f"  {OUTPUT_DIR}/fire_spread_simulation.tif")
    print(f"  {OUTPUT_DIR}/fire_spread_simulation.npy")
    print(f"  {OUTPUT_DIR}/simulation_metadata.json")

if __name__ == "__main__":
    main()
