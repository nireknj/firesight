"""
Feature Grid Generator
- Aligns all rasters to a common grid
- Fetches weather data from OpenWeatherMap
- Computes 11 features per grid cell
- Saves feature arrays for ML training and simulation
"""

import os
import numpy as np
import rasterio
from rasterio.warp import reproject, Resampling
import requests
from dotenv import load_dotenv
import warnings
warnings.filterwarnings('ignore')

# Load environment variables
load_dotenv()

# Paths
PROCESSED_DIR = r"C:\Users\Nirek Jaiswal\Desktop\Prac\data\processed"
OUTPUT_DIR = r"C:\Users\Nirek Jaiswal\Desktop\Prac\data\features"
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Target grid (Uttarakhand, WGS84)
TARGET_BOUNDS = {
    'west': 77.5,
    'east': 81.0,
    'south': 29.5,
    'north': 31.5
}
GRID_SIZE_M = 100  # 100m grid for ML/simulation

# Feature names
FEATURE_NAMES = [
    'ndvi',                # 0 - vegetation health
    'nbr',                 # 1 - burn index
    'surface_temp',        # 2 - land surface temperature
    'dryness_index',       # 3 - computed dryness
    'fuel_load',           # 4 - estimated fuel load
    'slope',               # 5 - terrain slope
    'elevation',           # 6 - elevation
    'wind_speed',          # 7 - wind speed m/s
    'humidity',            # 8 - relative humidity 0-1
    'dist_to_road',        # 9 - km to nearest road
    'historical_fire'      # 10 - fire frequency 0-1
]

def get_weather_data(lat, lon):
    """Fetch current weather from OpenWeatherMap."""
    api_key = os.getenv("OPENWEATHER_API_KEY")
    if not api_key:
        print("  [WARNING] No OpenWeatherMap API key, using defaults")
        return {
            'wind_speed': 5.0,
            'humidity': 0.5,
            'temperature': 25.0
        }
    
    try:
        url = f"http://api.openweathermap.org/data/2.5/weather?lat={lat}&lon={lon}&appid={api_key}&units=metric"
        response = requests.get(url, timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            return {
                'wind_speed': float(data['wind']['speed']),
                'humidity': float(data['main']['humidity']) / 100.0,
                'temperature': float(data['main']['temp'])
            }
        else:
            print(f"  [WARNING] Weather API error: {response.status_code}")
            return {'wind_speed': 5.0, 'humidity': 0.5, 'temperature': 25.0}
    except Exception as e:
        print(f"  [WARNING] Weather API exception: {e}")
        return {'wind_speed': 5.0, 'humidity': 0.5, 'temperature': 25.0}

def get_spatial_weather(features_shape, target_transform):
    """Fetch weather from multiple points and interpolate across grid."""
    print("\nFetching spatially varying weather data...")
    
    height, width = features_shape
    wind_speed_grid = np.zeros((height, width), dtype=np.float32)
    humidity_grid = np.zeros((height, width), dtype=np.float32)
    temp_grid = np.zeros((height, width), dtype=np.float32)
    
    sample_points = [
        (30.0, 80.0),
        (30.5, 79.5),
        (30.5, 80.5),
        (29.8, 78.5),
        (29.8, 79.5),
        (29.8, 80.5),
        (30.2, 78.5),
        (30.2, 79.5),
        (30.2, 80.5),
    ]
    
    weather_points = []
    for lat, lon in sample_points:
        weather = get_weather_data(lat, lon)
        weather_points.append((lat, lon, weather))
        print(f"    ({lat:.1f}, {lon:.1f}): wind={weather['wind_speed']:.1f}m/s, humidity={weather['humidity']:.2f}, temp={weather['temperature']:.1f}C")
    
    pixel_size_deg = GRID_SIZE_M / 111000.0
    
    for i in range(height):
        for j in range(width):
            lon = target_transform.c + j * pixel_size_deg
            lat = target_transform.f + i * (-pixel_size_deg)
            
            distances = []
            weights = []
            for plat, plon, pweather in weather_points:
                dist = np.sqrt((lat - plat)**2 + (lon - plon)**2)
                if dist < 1e-6:
                    distances = [dist]
                    weights = [1.0]
                    break
                distances.append(dist)
                weights.append(1.0 / (dist**2))
            
            weights = np.array(weights)
            weights = weights / weights.sum()
            
            wind_speed = sum(w * pweather['wind_speed'] for w, (_, _, pweather) in zip(weights, weather_points))
            humidity = sum(w * pweather['humidity'] for w, (_, _, pweather) in zip(weights, weather_points))
            temp = sum(w * pweather['temperature'] for w, (_, _, pweather) in zip(weights, weather_points))
            
            wind_speed_grid[i, j] = wind_speed
            humidity_grid[i, j] = humidity
            temp_grid[i, j] = temp
    
    print(f"  Wind speed range: {wind_speed_grid.min():.1f} to {wind_speed_grid.max():.1f} m/s")
    print(f"  Humidity range: {humidity_grid.min():.2f} to {humidity_grid.max():.2f}")
    print(f"  Temperature range: {temp_grid.min():.1f} to {temp_grid.max():.1f} C")
    
    return wind_speed_grid, humidity_grid, temp_grid

def load_and_resample(filepath, target_shape, target_transform):
    """Load a raster and resample to target grid."""
    if not os.path.exists(filepath):
        return None
    
    with rasterio.open(filepath) as src:
        if src.shape == target_shape and src.transform == target_transform:
            return src.read(1)
        
        dst = np.zeros(target_shape, dtype=np.float32)
        reproject(
            source=rasterio.band(src, 1),
            destination=dst,
            src_transform=src.transform,
            src_crs=src.crs,
            dst_transform=target_transform,
            dst_crs='EPSG:4326',
            resampling=Resampling.bilinear
        )
        return dst

def compute_dryness_index(ndvi, nbr, temp):
    """Compute dryness index from vegetation indices and temperature."""
    # Normalize temp to 0-1 range (assuming -10C to 50C)
    temp_norm = np.clip((temp - (-10)) / 60.0, 0, 1)
    
    # Dryness: high when NDVI low, NBR low, temp high
    dryness = (1 - ndvi) * 0.4 + (1 - nbr) * 0.3 + temp_norm * 0.3
    return np.clip(dryness, 0, 1)

def estimate_fuel_load(ndvi, elevation):
    """Estimate fuel load from NDVI and elevation."""
    # Higher NDVI = more vegetation = more fuel
    # Higher elevation = different vegetation types
    fuel = ndvi * 0.7 + np.clip(elevation / 3000.0, 0, 1) * 0.3
    return np.clip(fuel, 0, 1)

def compute_dist_to_road():
    """Compute distance to nearest road (simplified)."""
    # For now, use a simple distance from major highways
    # In production, use OSM road network
    print("  Computing distance to road...")
    # Placeholder: uniform random for demo
    return None

def compute_historical_fire():
    """Compute historical fire frequency from MODIS data."""
    print("  Computing historical fire frequency...")
    # Placeholder: would aggregate FIRMS points to grid
    return None

def main():
    print("=" * 60)
    print("FEATURE GRID GENERATOR")
    print("=" * 60)
    
    # Define target grid
    # Use 100m resolution (approx 0.0009 degrees)
    pixel_size_deg = GRID_SIZE_M / 111000.0  # degrees per pixel
    width = int((TARGET_BOUNDS['east'] - TARGET_BOUNDS['west']) / pixel_size_deg)
    height = int((TARGET_BOUNDS['north'] - TARGET_BOUNDS['south']) / pixel_size_deg)
    
    target_transform = rasterio.Affine(
        pixel_size_deg, 0, TARGET_BOUNDS['west'],
        0, -pixel_size_deg, TARGET_BOUNDS['north']
    )
    
    print(f"\nTarget grid:")
    print(f"  Size: {width} x {height} pixels")
    print(f"  Resolution: {GRID_SIZE_M}m ({pixel_size_deg:.6f} degrees)")
    print(f"  Bounds: {TARGET_BOUNDS}")
    
    # Initialize feature array
    features = np.zeros((11, height, width), dtype=np.float32)
    
    # 1. Load SRTM DEM and derive slope/elevation
    print("\nLoading SRTM data...")
    dem_path = os.path.join(PROCESSED_DIR, "uttarakhand_dem.tif")
    slope_path = os.path.join(PROCESSED_DIR, "uttarakhand_slope.tif")
    
    if os.path.exists(dem_path):
        dem = load_and_resample(dem_path, (height, width), target_transform)
        if dem is not None:
            features[6, :, :] = dem  # elevation
            print(f"  DEM loaded: min={dem.min():.0f}m, max={dem.max():.0f}m")
    
    if os.path.exists(slope_path):
        slope = load_and_resample(slope_path, (height, width), target_transform)
        if slope is not None:
            features[5, :, :] = slope  # slope
            print(f"  Slope loaded: min={slope.min():.1f}°, max={slope.max():.1f}°")
    
    # 2. Load Sentinel-2 NDVI/NBR
    print("\nLoading Sentinel-2 data...")
    ndvi_path = os.path.join(PROCESSED_DIR, "s2_1000x1000_ndvi.tif")
    nbr_path = os.path.join(PROCESSED_DIR, "s2_1000x1000_nbr.tif")
    
    if os.path.exists(ndvi_path):
        ndvi = load_and_resample(ndvi_path, (height, width), target_transform)
        if ndvi is not None:
            features[0, :, :] = ndvi
            print(f"  NDVI loaded: min={ndvi.min():.4f}, max={ndvi.max():.4f}")
    
    if os.path.exists(nbr_path):
        nbr = load_and_resample(nbr_path, (height, width), target_transform)
        if nbr is not None:
            features[1, :, :] = nbr
            print(f"  NBR loaded: min={nbr.min():.4f}, max={nbr.max():.4f}")
    
    # 3. Load Landsat thermal
    print("\nLoading Landsat thermal data...")
    # Use the best scene (LC09_20240613, 5.76% clouds)
    thermal_path = os.path.join(
        PROCESSED_DIR, 
        "LC09_L2SP_145039_20240613_20240614_02_T1_thermal_celsius.tif"
    )
    
    if os.path.exists(thermal_path):
        temp = load_and_resample(thermal_path, (height, width), target_transform)
        if temp is not None:
            # Normalize temperature to 0-1
            temp_norm = np.clip((temp - (-10)) / 60.0, 0, 1)
            features[2, :, :] = temp_norm
            print(f"  Thermal loaded: {temp.min():.1f}°C to {temp.max():.1f}°C")
    
    # 4. Compute derived features
    print("\nComputing derived features...")
    ndvi = features[0, :, :]
    nbr = features[1, :, :]
    temp_norm = features[2, :, :]
    
    # Dryness index
    dryness = compute_dryness_index(ndvi, nbr, temp_norm * 60 - 10)
    features[3, :, :] = dryness
    print(f"  Dryness index: min={dryness.min():.4f}, max={dryness.max():.4f}")
    
    # Fuel load
    fuel = estimate_fuel_load(ndvi, features[6, :, :])
    features[4, :, :] = fuel
    print(f"  Fuel load: min={fuel.min():.4f}, max={fuel.max():.4f}")
    
    # 5. Fetch spatially varying weather data
    print("\nFetching weather data...")
    wind_speed_grid, humidity_grid, temp_grid = get_spatial_weather(
        (height, width), target_transform
    )
    
    features[7, :, :] = np.clip(wind_speed_grid / 20.0, 0, 1)
    features[8, :, :] = np.clip(humidity_grid, 0, 1)
    
    # 6. Distance to road (placeholder)
    print("\nComputing distance to road...")
    # Simple approximation: distance from major towns
    # In production, use OSM road network
    dist_to_road = np.ones((height, width), dtype=np.float32) * 0.5  # placeholder
    features[9, :, :] = dist_to_road
    print(f"  Distance to road: placeholder (uniform 0.5)")
    
    # 7. Historical fire frequency (placeholder)
    print("\nComputing historical fire frequency...")
    # Would aggregate MODIS FIRMS points to grid
    # For now, use a simple random pattern for demo
    historical = np.zeros((height, width), dtype=np.float32)
    features[10, :, :] = historical
    print(f"  Historical fire: placeholder (zeros)")
    
    # 8. Save feature grid
    print("\nSaving feature grid...")
    output_path = os.path.join(OUTPUT_DIR, "uttarakhand_features_100m.tif")
    
    with rasterio.open(
        output_path,
        'w',
        driver='GTiff',
        height=height,
        width=width,
        count=11,
        dtype=np.float32,
        crs='EPSG:4326',
        transform=target_transform,
        nodata=-9999
    ) as dst:
        for i in range(11):
            dst.write(features[i, :, :], i + 1)
            dst.set_band_description(i + 1, FEATURE_NAMES[i])
    
    print(f"  Saved: {output_path}")
    
    # 9. Save as numpy array for ML
    np_path = os.path.join(OUTPUT_DIR, "uttarakhand_features_100m.npy")
    np.save(np_path, features)
    print(f"  Saved: {np_path}")
    
    # 10. Print summary
    print("\n" + "=" * 60)
    print("FEATURE GRID SUMMARY")
    print("=" * 60)
    print(f"\nGrid size: {width} x {height} pixels")
    print(f"Resolution: {GRID_SIZE_M}m")
    print(f"Total cells: {width * height:,}")
    print(f"\nFeature statistics:")
    for i, name in enumerate(FEATURE_NAMES):
        data = features[i, :, :]
        valid = data[data != -9999]
        if len(valid) > 0:
            print(f"  {name:20s}: min={valid.min():.4f}, max={valid.max():.4f}, mean={valid.mean():.4f}")
        else:
            print(f"  {name:20s}: ALL NO-DATA")
    
    print(f"\nOutput files:")
    print(f"  {output_path}")
    print(f"  {np_path}")
    
    return features

if __name__ == "__main__":
    features = main()
