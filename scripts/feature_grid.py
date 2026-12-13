"""
Build Feature Grid v5 with Real Historical Fire Frequency
- Loads v4 feature grid
- Patches in real historical fire frequency from MODIS aggregation
- Recomputes dryness and fuel load using fire frequency
- Saves as v5
"""
import os
import numpy as np
import rasterio
import warnings
warnings.filterwarnings('ignore')

FEATURES_DIR = r"C:\Users\Nirek Jaiswal\Desktop\Prac\data\features"
OUTPUT_DIR = FEATURES_DIR

GRID_SIZE_M = 100
TARGET_BOUNDS = {
    'west': 77.5, 'east': 81.0,
    'south': 29.5, 'north': 31.5
}

def load_and_resample(filepath, target_shape, target_transform):
    if not os.path.exists(filepath):
        return None
    with rasterio.open(filepath) as src:
        if src.shape == target_shape and src.transform == target_transform:
            return src.read(1)
        dst = np.zeros(target_shape, dtype=np.float32)
        rasterio.warp.reproject(
            source=rasterio.band(src, 1),
            destination=dst,
            src_transform=src.transform,
            src_crs=src.crs,
            dst_transform=target_transform,
            dst_crs='EPSG:4326',
            resampling=rasterio.warp.Resampling.bilinear
        )
        return dst

def main():
    print("=" * 60)
    print("BUILD FEATURE GRID v5 - WITH REAL HISTORICAL FIRE")
    print("=" * 60)
    
    v4_path = os.path.join(FEATURES_DIR, "uttarakhand_features_100m_v4.tif")
    if not os.path.exists(v4_path):
        print("[ERROR] v4 feature grid not found. Run patch_weather.py first.")
        return
    
    with rasterio.open(v4_path) as src:
        features = src.read()
        profile = src.profile
    
    height, width = features.shape[1], features.shape[2]
    pixel_size_deg = GRID_SIZE_M / 111000.0
    target_transform = rasterio.Affine(
        pixel_size_deg, 0, TARGET_BOUNDS['west'],
        0, -pixel_size_deg, TARGET_BOUNDS['north']
    )
    target_shape = (height, width)
    
    print(f"Loaded v4 grid: {width}x{height}")
    
    # 1. Load real historical fire frequency
    print("\n[1/3] Loading historical fire frequency...")
    fire_freq_path = os.path.join(FEATURES_DIR, "uttarakhand_fire_frequency.tif")
    fire_count_path = os.path.join(FEATURES_DIR, "uttarakhand_fire_count.tif")
    
    fire_freq = load_and_resample(fire_freq_path, target_shape, target_transform)
    fire_count = load_and_resample(fire_count_path, target_shape, target_transform)
    
    if fire_freq is not None:
        valid_fire = fire_freq[fire_freq > -9999]
        print(f"  Fire frequency: {len(valid_fire):,} cells, range {valid_fire.min():.4f} to {valid_fire.max():.4f}")
        features[10, :, :] = fire_freq
    else:
        print("  [WARNING] Fire frequency not found, using zeros")
    
    # 2. Load real distance to road
    print("\n[2/3] Loading distance to road...")
    dist_road_path = os.path.join(FEATURES_DIR, "uttarakhand_dist_to_road.tif")
    dist_road = load_and_resample(dist_road_path, target_shape, target_transform)
    
    if dist_road is not None:
        max_dist = dist_road.max()
        if max_dist > 0:
            dist_road_norm = np.clip(dist_road / max_dist, 0, 1)
        else:
            dist_road_norm = dist_road
        features[9, :, :] = dist_road_norm
        print(f"  Distance to road: min={dist_road_norm.min():.4f}, max={dist_road_norm.max():.4f}")
    else:
        print("  [WARNING] Distance to road not found, using placeholder")
    
    # 3. Recompute dryness and fuel load with fire frequency
    print("\n[3/3] Recomputing derived features...")
    ndvi = features[0, :, :]
    nbr = features[1, :, :]
    temp_norm = features[2, :, :]
    elevation = features[6, :, :]
    fire_freq_data = features[10, :, :]
    
    valid_mask = (ndvi > -9999) & (nbr > -9999) & (temp_norm > -9999) & (elevation > -9999)
    
    # Enhanced dryness index with fire frequency
    dryness = np.full(target_shape, -9999, dtype=np.float32)
    if np.any(valid_mask):
        temp_orig = temp_norm[valid_mask] * 60 - 10
        fire_component = np.clip(fire_freq_data[valid_mask] * 2.0, 0, 1)
        dry_val = (
            (1 - ndvi[valid_mask]) * 0.3 +
            (1 - nbr[valid_mask]) * 0.2 +
            np.clip((temp_orig - (-10)) / 60.0, 0, 1) * 0.2 +
            fire_component * 0.3
        )
        dryness[valid_mask] = np.clip(dry_val, 0, 1)
    features[3, :, :] = dryness
    valid_dry = dryness[dryness > -9999]
    print(f"  Dryness: {len(valid_dry):,} cells, range {valid_dry.min():.4f} to {valid_dry.max():.4f}")
    
    # Enhanced fuel load with fire frequency
    fuel = np.full(target_shape, -9999, dtype=np.float32)
    if np.any(valid_mask):
        fire_fuel_component = np.clip(fire_freq_data[valid_mask] * 1.5, 0, 1)
        fuel_val = (
            ndvi[valid_mask] * 0.5 +
            np.clip(elevation[valid_mask] / 3000.0, 0, 1) * 0.2 +
            fire_fuel_component * 0.3
        )
        fuel[valid_mask] = np.clip(fuel_val, 0, 1)
    features[4, :, :] = fuel
    valid_fuel = fuel[fuel > -9999]
    print(f"  Fuel: {len(valid_fuel):,} cells, range {valid_fuel.min():.4f} to {valid_fuel.max():.4f}")
    
    # 4. Save v5
    print("\nSaving v5 feature grid...")
    output_path = os.path.join(OUTPUT_DIR, "uttarakhand_features_100m_v5.tif")
    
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
            dst.set_band_description(i + 1, [
                'ndvi', 'nbr', 'surface_temp', 'dryness_index', 'fuel_load',
                'slope', 'elevation', 'wind_speed', 'humidity',
                'dist_to_road', 'historical_fire'
            ][i])
    
    np_path = os.path.join(OUTPUT_DIR, "uttarakhand_features_100m_v5.npy")
    np.save(np_path, features)
    
    print(f"  Saved: {output_path}")
    print(f"  Saved: {np_path}")
    
    print("\n" + "=" * 60)
    print("FEATURE GRID v5 SUMMARY")
    print("=" * 60)
    print(f"\nGrid: {width} x {height} pixels ({GRID_SIZE_M}m)")
    print(f"Total cells: {width * height:,}")
    print(f"\nFeature coverage:")
    feature_names = [
        'ndvi', 'nbr', 'surface_temp', 'dryness_index', 'fuel_load',
        'slope', 'elevation', 'wind_speed', 'humidity',
        'dist_to_road', 'historical_fire'
    ]
    for i, name in enumerate(feature_names):
        data = features[i, :, :]
        valid = data[data > -9999]
        coverage = len(valid) / data.size * 100
        if len(valid) > 0:
            print(f"  {name:20s}: {coverage:5.1f}% coverage, range {valid.min():.4f} to {valid.max():.4f}")
        else:
            print(f"  {name:20s}: 0.0% coverage")
    
    print("\n" + "=" * 60)
    print("v5 BUILD COMPLETE")
    print("=" * 60)

if __name__ == "__main__":
    main()
