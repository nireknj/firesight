"""
ESA WorldCover Land Cover Integration
- Downloads Uttarakhand tile from Copernicus CDSE
- Maps land cover classes to fuel load models
- Updates feature grid with realistic fuel classification
"""
import os
import numpy as np
import rasterio
from rasterio.warp import reproject, Resampling
import requests
import json
import warnings
warnings.filterwarnings('ignore')

# Paths
FEATURES_DIR = r"C:\Users\Nirek Jaiswal\Desktop\Prac\data\features"
PROCESSED_DIR = r"C:\Users\Nirek Jaiswal\Desktop\Prac\data\processed"
OUTPUT_DIR = FEATURES_DIR
os.makedirs(OUTPUT_DIR, exist_ok=True)

TARGET_BOUNDS = {
    'west': 77.5, 'east': 81.0,
    'south': 29.5, 'north': 31.5
}
GRID_SIZE_M = 100

# ESA WorldCover v100 legend
# 10: Tree cover, 20: Shrubland, 30: Grassland, 40: Cropland, 50: Built-up, 
# 60: Bare/sparse, 70: Snow/ice, 80: Water, 90: Wetland, 95: Mangroves, 100: Moss/lichen
LANDCOVER_FUEL_MODEL = {
    10: 0.9,   # Tree cover - high fuel load
    20: 0.6,   # Shrubland - moderate fuel load
    30: 0.4,   # Grassland - low-moderate fuel
    40: 0.2,   # Cropland - low fuel (harvested)
    50: 0.1,   # Built-up - very low fuel
    60: 0.05,  # Bare/sparse - minimal fuel
    70: 0.0,   # Snow/ice - no fuel
    80: 0.0,   # Water - no fuel
    90: 0.5,   # Wetland - moderate fuel
    95: 0.8,   # Mangroves - high fuel
    100: 0.3,  # Moss/lichen - low fuel
}

def download_esa_worldcover():
    """Download ESA WorldCover for Uttarakhand region from CDSE."""
    print("=" * 60)
    print("ESA WORLDCOVER DOWNLOAD")
    print("=" * 60)
    
    output_path = os.path.join(PROCESSED_DIR, "esa_worldcover_uttarakhand.tif")
    
    if os.path.exists(output_path):
        print(f"[SKIP] Already downloaded: {output_path}")
        return output_path
    
    print("\nDownloading ESA WorldCover 10m from Copernicus CDSE...")
    print("Note: This requires valid SH_CLIENT_ID and SH_CLIENT_SECRET")
    
    client_id = os.getenv("SH_CLIENT_ID")
    client_secret = os.getenv("SH_CLIENT_SECRET")
    
    if not client_id or not client_secret:
        print("[WARNING] No CDSE credentials found. Using simulated land cover.")
        return None
    
    try:
        auth_url = "https://identity.dataspace.copernicus.eu/auth/realms/CDSE/protocol/openid-connect/token"
        auth_data = {
            'grant_type': 'client_credentials',
            'client_id': client_id,
            'client_secret': client_secret
        }
        
        response = requests.post(auth_url, data=auth_data, timeout=30)
        if response.status_code != 200:
            print(f"[ERROR] Authentication failed: {response.status_code}")
            return None
        
        token = response.json()['access_token']
        
        evalscript = """
        // ESA WorldCover v100
        return [
            datasources.WORLDCOVER_2021
        ];
        """
        
        request_body = {
            "input": {
                "bounds": {
                    "bbox": [77.5, 29.5, 81.0, 31.5],
                    "properties": {"crs": "http://www.opengis.net/def/crs/OGC/1.3/CRS84"}
                },
                "data": [{"dataFilter": {}, "type": "WORLDCOVER_2021"}]
            },
            "output": {
                "width": 3885,
                "height": 2220,
                "responses": [{"format": {"type": "image/tiff"}, "identifier": "default"}] 
            },
            "evalscript": evalscript
        }
        
        headers = {
            'Authorization': f'Bearer {token}',
            'Content-Type': 'application/json'
        }
        
        process_url = "https://sh.dataspace.copernicus.eu/api/v1/process"
        response = requests.post(process_url, headers=headers, json=request_body, timeout=120)
        
        if response.status_code == 200:
            with open(output_path, 'wb') as f:
                f.write(response.content)
            print(f"[OK] Downloaded: {output_path}")
            return output_path
        else:
            print(f"[ERROR] Download failed: {response.status_code}")
            return None
            
    except Exception as e:
        print(f"[ERROR] Download failed: {e}")
        return None

def create_simulated_landcover():
    """Create simulated land cover based on elevation and NDVI when real data unavailable."""
    print("\nCreating simulated land cover from elevation + NDVI...")
    
    pixel_size_deg = GRID_SIZE_M / 111000.0
    width = int((TARGET_BOUNDS['east'] - TARGET_BOUNDS['west']) / pixel_size_deg)
    height = int((TARGET_BOUNDS['north'] - TARGET_BOUNDS['south']) / pixel_size_deg)
    target_transform = rasterio.Affine(
        pixel_size_deg, 0, TARGET_BOUNDS['west'],
        0, -pixel_size_deg, TARGET_BOUNDS['north']
    )
    
    dem_path = os.path.join(PROCESSED_DIR, "uttarakhand_dem.tif")
    ndvi_path = os.path.join(PROCESSED_DIR, "s2_1000x1000_ndvi.tif")
    
    dem = np.zeros((height, width), dtype=np.float32)
    ndvi = np.zeros((height, width), dtype=np.float32)
    
    if os.path.exists(dem_path):
        with rasterio.open(dem_path) as src:
            reproject(
                source=rasterio.band(src, 1),
                destination=dem,
                src_transform=src.transform,
                src_crs=src.crs,
                dst_transform=target_transform,
                dst_crs='EPSG:4326',
                resampling=Resampling.bilinear
            )
        print(f"  DEM loaded for land cover simulation")
    
    if os.path.exists(ndvi_path):
        with rasterio.open(ndvi_path) as src:
            reproject(
                source=rasterio.band(src, 1),
                destination=ndvi,
                src_transform=src.transform,
                src_crs=src.crs,
                dst_transform=target_transform,
                dst_crs='EPSG:4326',
                resampling=Resampling.bilinear
            )
        print(f"  NDVI loaded for land cover simulation")
    
    landcover = np.zeros((height, width), dtype=np.uint8)
    
    for i in range(height):
        for j in range(width):
            elev = dem[i, j]
            ndvi_val = ndvi[i, j]
            
            if elev <= -9999:
                landcover[i, j] = 60
                continue
            
            if ndvi_val <= -9999:
                ndvi_val = 0.3
            
            if elev > 3500:
                landcover[i, j] = 70
            elif elev > 2500:
                if ndvi_val > 0.5:
                    landcover[i, j] = 10
                elif ndvi_val > 0.3:
                    landcover[i, j] = 20
                else:
                    landcover[i, j] = 60
            elif elev > 1500:
                if ndvi_val > 0.6:
                    landcover[i, j] = 10
                elif ndvi_val > 0.4:
                    landcover[i, j] = 20
                elif ndvi_val > 0.2:
                    landcover[i, j] = 30
                else:
                    landcover[i, j] = 60
            else:
                if ndvi_val > 0.5:
                    landcover[i, j] = 10
                elif ndvi_val > 0.3:
                    landcover[i, j] = 30
                elif ndvi_val > 0.1:
                    landcover[i, j] = 40
                else:
                    landcover[i, j] = 60
    
    unique, counts = np.unique(landcover, return_counts=True)
    print(f"  Land cover classes: {dict(zip(unique, counts))}")
    
    output_path = os.path.join(PROCESSED_DIR, "landcover_simulated.tif")
    with rasterio.open(
        output_path,
        'w',
        driver='GTiff',
        height=height,
        width=width,
        count=1,
        dtype=np.uint8,
        crs='EPSG:4326',
        transform=target_transform,
        nodata=0
    ) as dst:
        dst.write(landcover, 1)
    
    print(f"  Saved: {output_path}")
    return output_path

def landcover_to_fuel(landcover_path, target_shape, target_transform):
    """Convert land cover to fuel load."""
    print("\nConverting land cover to fuel load...")
    
    if not os.path.exists(landcover_path):
        return None
    
    with rasterio.open(landcover_path) as src:
        landcover = np.zeros(target_shape, dtype=np.float32)
        reproject(
            source=rasterio.band(src, 1),
            destination=landcover,
            src_transform=src.transform,
            src_crs=src.crs,
            dst_transform=target_transform,
            dst_crs='EPSG:4326',
            resampling=Resampling.nearest
        )
    
    fuel = np.zeros(target_shape, dtype=np.float32)
    for class_id, fuel_value in LANDCOVER_FUEL_MODEL.items():
        fuel[landcover == class_id] = fuel_value
    
    valid = fuel > 0
    if np.any(valid):
        print(f"  Fuel load: {valid.sum():,} cells, range {fuel[valid].min():.2f} to {fuel[valid].max():.2f}")
    
    return fuel

def update_feature_grid_v6():
    """Build v6 feature grid with land cover fuel model."""
    print("\n" + "=" * 60)
    print("BUILD FEATURE GRID v6 - WITH LAND COVER FUEL MODEL")
    print("=" * 60)
    
    v5_path = os.path.join(OUTPUT_DIR, "uttarakhand_features_100m_v5.tif")
    if not os.path.exists(v5_path):
        print("[ERROR] v5 feature grid not found")
        return
    
    with rasterio.open(v5_path) as src:
        features = src.read()
        profile = src.profile
    
    height, width = features.shape[1], features.shape[2]
    pixel_size_deg = GRID_SIZE_M / 111000.0
    target_transform = rasterio.Affine(
        pixel_size_deg, 0, TARGET_BOUNDS['west'],
        0, -pixel_size_deg, TARGET_BOUNDS['north']
    )
    target_shape = (height, width)
    
    landcover_path = download_esa_worldcover()
    
    if landcover_path is None:
        landcover_path = create_simulated_landcover()
    
    if landcover_path and os.path.exists(landcover_path):
        fuel = landcover_to_fuel(landcover_path, target_shape, target_transform)
        if fuel is not None:
            features[4, :, :] = fuel
            print("  Updated fuel_load channel with land cover model")
    
    output_path = os.path.join(OUTPUT_DIR, "uttarakhand_features_100m_v6.tif")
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
    
    np_path = os.path.join(OUTPUT_DIR, "uttarakhand_features_100m_v6.npy")
    np.save(np_path, features)
    
    print(f"\nSaved: {output_path}")
    print(f"Saved: {np_path}")
    print("=" * 60)
    print("v6 BUILD COMPLETE")
    print("=" * 60)

if __name__ == "__main__":
    update_feature_grid_v6()
