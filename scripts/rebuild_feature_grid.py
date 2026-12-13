"""
Rebuild Feature Grid with Mosaicked Sentinel-2
- Mosaics all Sentinel-2 NDVI/NBR scenes into a unified layer
- Aligns all features to the common 100m Uttarakhand grid
- Computes all 11 features including placeholders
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
GRID_SIZE_M = 100

FEATURE_NAMES = [
    'ndvi', 'nbr', 'surface_temp', 'dryness_index', 'fuel_load',
    'slope', 'elevation', 'wind_speed', 'humidity',
    'dist_to_road', 'historical_fire'
]

def get_weather_data(lat, lon):
    """Fetch current weather from OpenWeatherMap."""
    api_key = os.getenv("OPENWEATHER_API_KEY")
    if not api_key:
        return {'wind_speed': 5.0, 'humidity': 0.5, 'temperature': 25.0}
    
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
    except Exception:
        pass
    return {'wind_speed': 5.0, 'humidity': 0.5, 'temperature': 25.0}

def find_processed_files(pattern):
    """Find all files matching a pattern in processed directory."""
    files = []
    for f in os.listdir(PROCESSED_DIR):
        if pattern in f and f.endswith('.tif'):
            files.append(os.path.join(PROCESSED_DIR, f))
    return sorted(files)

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

def mosaic_rasters_to_target(files, target_shape, target_transform):
    """Mosaic multiple rasters by reprojecting each to target and taking first valid."""
    print(f"  Mosaicking {len(files)} scenes to target grid...")
    
    # Initialize with no-data
    mosaic = np.full(target_shape, -9999, dtype=np.float32)
    valid_mask = np.zeros(target_shape, dtype=bool)
    
    count = 0
    for f in files:
        if not os.path.exists(f):
            continue
        try:
            with rasterio.open(f) as src:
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
                
                # Update mosaic where current data is valid and not yet filled
                valid = dst > -9999
                new_valid = valid & ~valid_mask
                mosaic[new_valid] = dst[new_valid]
                valid_mask |= valid
                count += 1
        except Exception as e:
            print(f"    [WARNING] Skipping {os.path.basename(f)}: {e}")
    
    print(f"  Mosaic: {count} scenes processed, {valid_mask.sum():,} valid pixels")
    return mosaic

def main():
    print("=" * 60)
    print("REBUILD FEATURE GRID WITH MOSAICKED SENTINEL-2")
    print("=" * 60)
    
    # Define target grid
    pixel_size_deg = GRID_SIZE_M / 111000.0
    width = int((TARGET_BOUNDS['east'] - TARGET_BOUNDS['west']) / pixel_size_deg)
    height = int((TARGET_BOUNDS['north'] - TARGET_BOUNDS['south']) / pixel_size_deg)
    
    target_transform = rasterio.Affine(
        pixel_size_deg, 0, TARGET_BOUNDS['west'],
        0, -pixel_size_deg, TARGET_BOUNDS['north']
    )
    
    target_shape = (height, width)
    
    print(f"\nTarget grid: {width} x {height} pixels ({GRID_SIZE_M}m resolution)")
    
    # Initialize feature array
    features = np.zeros((11, height, width), dtype=np.float32)
    
    # 1. Load SRTM data
    print("\n[1/5] Loading SRTM data...")
    dem_path = os.path.join(PROCESSED_DIR, "uttarakhand_dem.tif")
    slope_path = os.path.join(PROCESSED_DIR, "uttarakhand_slope.tif")
    
    if os.path.exists(dem_path):
        dem = load_and_resample(dem_path, target_shape, target_transform)
        if dem is not None:
            features[6, :, :] = dem
            print(f"  DEM: min={dem.min():.0f}m, max={dem.max():.0f}m")
    
    if os.path.exists(slope_path):
        slope = load_and_resample(slope_path, target_shape, target_transform)
        if slope is not None:
            features[5, :, :] = slope
            print(f"  Slope: min={slope.min():.1f}°, max={slope.max():.1f}°")
    
    # 2. Mosaic Sentinel-2 NDVI/NBR
    print("\n[2/5] Mosaicking Sentinel-2 NDVI/NBR...")
    
    ndvi_files = find_processed_files("_ndvi.tif")
    nbr_files = find_processed_files("_nbr.tif")
    
    print(f"  Found {len(ndvi_files)} NDVI scenes")
    print(f"  Found {len(nbr_files)} NBR scenes")
    
    if ndvi_files:
        ndvi = mosaic_rasters_to_target(ndvi_files, target_shape, target_transform)
        features[0, :, :] = ndvi
        valid_ndvi = ndvi[ndvi > -9999]
        print(f"  NDVI: {len(valid_ndvi):,} valid pixels, range {valid_ndvi.min():.4f} to {valid_ndvi.max():.4f}")
    
    if nbr_files:
        nbr = mosaic_rasters_to_target(nbr_files, target_shape, target_transform)
        features[1, :, :] = nbr
        valid_nbr = nbr[nbr > -9999]
        print(f"  NBR: {len(valid_nbr):,} valid pixels, range {valid_nbr.min():.4f} to {valid_nbr.max():.4f}")
    
    # 3. Load Landsat thermal
    print("\n[3/5] Loading Landsat thermal...")
    thermal_path = os.path.join(
        PROCESSED_DIR,
        "LC09_L2SP_145039_20240613_20240614_02_T1_thermal_celsius.tif"
    )
    
    if os.path.exists(thermal_path):
        temp = load_and_resample(thermal_path, target_shape, target_transform)
        if temp is not None:
            temp_valid = temp[temp > -9999]
            if len(temp_valid) > 0:
                temp_norm = np.clip((temp - (-10)) / 60.0, 0, 1)
                temp_norm[temp < -9999] = -9999
                features[2, :, :] = temp_norm
                print(f"  Thermal: {temp_valid.min():.1f}°C to {temp_valid.max():.1f}°C")
    
    # 4. Compute derived features
    print("\n[4/5] Computing derived features...")
    ndvi = features[0, :, :]
    nbr = features[1, :, :]
    temp_norm = features[2, :, :]
    elevation = features[6, :, :]
    
    valid_mask = (ndvi > -9999) & (nbr > -9999) & (temp_norm > -9999)
    
    # Dryness index
    dryness = np.full(target_shape, -9999, dtype=np.float32)
    if np.any(valid_mask):
        temp_orig = temp_norm[valid_mask] * 60 - 10
        dry_val = (1 - ndvi[valid_mask]) * 0.4 + (1 - nbr[valid_mask]) * 0.3 + np.clip((temp_orig - (-10)) / 60.0, 0, 1) * 0.3
        dryness[valid_mask] = np.clip(dry_val, 0, 1)
    features[3, :, :] = dryness
    valid_dry = dryness[dryness > -9999]
    print(f"  Dryness: {len(valid_dry):,} cells, range {valid_dry.min():.4f} to {valid_dry.max():.4f}")
    
    # Fuel load
    fuel = np.full(target_shape, -9999, dtype=np.float32)
    if np.any(valid_mask):
        fuel_val = ndvi[valid_mask] * 0.7 + np.clip(elevation[valid_mask] / 3000.0, 0, 1) * 0.3
        fuel[valid_mask] = np.clip(fuel_val, 0, 1)
    features[4, :, :] = fuel
    valid_fuel = fuel[fuel > -9999]
    print(f"  Fuel: {len(valid_fuel):,} cells, range {valid_fuel.min():.4f} to {valid_fuel.max():.4f}")
    
    # 5. Load historical fire frequency
    print("\n[5/5] Loading historical fire frequency...")
    fire_freq_path = os.path.join(OUTPUT_DIR, "uttarakhand_fire_frequency.tif")
    
    if os.path.exists(fire_freq_path):
        fire_freq = load_and_resample(fire_freq_path, target_shape, target_transform)
        if fire_freq is not None:
            features[10, :, :] = fire_freq
            valid_fire = fire_freq[fire_freq > -9999]
            print(f"  Historical fire: {len(valid_fire):,} cells, range {valid_fire.min():.4f} to {valid_fire.max():.4f}")
    
    # Weather
    print("\nFetching weather data...")
    center_lat = (TARGET_BOUNDS['south'] + TARGET_BOUNDS['north']) / 2
    center_lon = (TARGET_BOUNDS['west'] + TARGET_BOUNDS['east']) / 2
    weather = get_weather_data(center_lat, center_lon)
    print(f"  Weather: wind={weather['wind_speed']}m/s, humidity={weather['humidity']:.2f}, temp={weather['temperature']}°C")
    
    features[7, :, :] = weather['wind_speed'] / 20.0
    features[8, :, :] = weather['humidity']
    features[9, :, :] = 0.5
    
    # 6. Save
    print("\nSaving feature grid...")
    output_path = os.path.join(OUTPUT_DIR, "uttarakhand_features_100m_v2.tif")
    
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
    
    np_path = os.path.join(OUTPUT_DIR, "uttarakhand_features_100m_v2.npy")
    np.save(np_path, features)
    print(f"  Saved: {np_path}")
    
    print("\n" + "=" * 60)
    print("FEATURE GRID SUMMARY (v2)")
    print("=" * 60)
    print(f"\nGrid: {width} x {height} pixels ({GRID_SIZE_M}m)")
    print(f"Total cells: {width * height:,}")
    print(f"\nFeature coverage:")
    for i, name in enumerate(FEATURE_NAMES):
        data = features[i, :, :]
        valid = data[data > -9999]
        coverage = len(valid) / data.size * 100
        if len(valid) > 0:
            print(f"  {name:20s}: {coverage:5.1f}% coverage, range {valid.min():.4f} to {valid.max():.4f}")
        else:
            print(f"  {name:20s}: 0.0% coverage")

if __name__ == "__main__":
    main()
