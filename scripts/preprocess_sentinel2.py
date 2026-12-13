"""
Sentinel-2 Preprocessing Pipeline
- Normalize uint8 bands to float32 [0, 1]
- Compute NDVI and NBR indices
- Save processed rasters
"""

import os
import numpy as np
import rasterio
from rasterio.warp import reproject, Resampling, calculate_default_transform
import warnings
warnings.filterwarnings('ignore')

# Paths
S2_DIR = r"C:\Users\Nirek Jaiswal\Desktop\Prac\data\sentinel2\raw"
OUTPUT_DIR = r"C:\Users\Nirek Jaiswal\Desktop\Prac\data\processed"
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Target bounds (Uttarakhand, WGS84)
TARGET_BOUNDS = {
    'west': 77.5,
    'east': 81.0,
    'south': 29.5,
    'north': 31.5
}

def find_sentinel2_files():
    """Find all Sentinel-2 response.tiff files."""
    files = []
    for root, dirs, filenames in os.walk(S2_DIR):
        for f in filenames:
            if f == 'response.tiff':
                files.append(os.path.join(root, f))
    return sorted(files)

def normalize_bands(data):
    """Normalize uint8 bands (0-255) to float32 [0, 1]."""
    print(f"  Normalizing uint8 -> float32 [0, 1]")
    normalized = data.astype(np.float32) / 255.0
    
    print(f"  Normalized range: [{normalized.min():.4f}, {normalized.max():.4f}]")
    return normalized

def compute_indices(data):
    """Compute NDVI and NBR from normalized bands."""
    print(f"  Computing indices...")
    print(f"  DEBUG: data shape in compute_indices = {data.shape}")
    
    b04 = data[0, :, :]  # Red
    b08 = data[1, :, :]  # NIR
    b12 = data[2, :, :]  # SWIR
    
    print(f"  DEBUG: b04 shape = {b04.shape}")
    
    # NDVI = (NIR - Red) / (NIR + Red)
    ndvi = (b08 - b04) / (b08 + b04 + 1e-10)
    
    # NBR = (NIR - SWIR) / (NIR + SWIR)
    nbr = (b08 - b12) / (b08 + b12 + 1e-10)
    
    print(f"  DEBUG: ndvi shape = {ndvi.shape}")
    print(f"  NDVI range: [{ndvi.min():.4f}, {ndvi.max():.4f}]")
    print(f"  NBR range:  [{nbr.min():.4f}, {nbr.max():.4f}]")
    
    return ndvi, nbr

def save_raster(data, output_path, transform, crs, nodata_value=None):
    """Save single-band raster to GeoTIFF."""
    with rasterio.open(
        output_path,
        'w',
        driver='GTiff',
        height=data.shape[0],
        width=data.shape[1],
        count=1,
        dtype=data.dtype,
        crs=crs,
        transform=transform,
        nodata=nodata_value
    ) as dst:
        dst.write(data, 1)
    print(f"  Saved: {os.path.basename(output_path)}")

def process_sentinel2_file(filepath):
    """Process a single Sentinel-2 response.tiff file."""
    print(f"\nProcessing: {filepath}")
    
    with rasterio.open(filepath) as src:
        data = src.read()
        print(f"  Input shape: {data.shape}")
        print(f"  Input CRS: {src.crs}")
        print(f"  Input bounds: {src.bounds}")
        print(f"  Input dtype: {data.dtype}")
        
        # Normalize bands
        normalized = normalize_bands(data)
        
        # Compute indices
        ndvi, nbr = compute_indices(normalized)
        
        # Create unique output name from input path
        dir_name = os.path.basename(os.path.dirname(filepath))
        base_name = f"s2_{dir_name}"
        
        # Calculate proper transform from bounds
        # Each scene is ~0.1° x 0.1° (10km x 10km) at 1000x1000 pixels
        west = src.bounds.left
        north = src.bounds.top
        pixel_size = (src.bounds.right - src.bounds.left) / src.width
        transform = rasterio.Affine(
            pixel_size, 0, west,
            0, -pixel_size, north
        )
        
        # Save normalized bands as multi-band GeoTIFF
        output_path = os.path.join(OUTPUT_DIR, f"{base_name}_bands.tif")
        with rasterio.open(
            output_path,
            'w',
            driver='GTiff',
            height=src.height,
            width=src.width,
            count=3,
            dtype=rasterio.float32,
            crs=src.crs,
            transform=transform,
            nodata=-9999
        ) as dst:
            for i in range(3):
                dst.write(normalized[i, :, :], i + 1)
        print(f"  Saved: {base_name}_bands.tif")
        
        # Save NDVI
        save_raster(
            ndvi.astype(np.float32),
            os.path.join(OUTPUT_DIR, f"{base_name}_ndvi.tif"),
            transform,
            src.crs,
            nodata_value=-9999
        )
        
        # Save NBR
        save_raster(
            nbr.astype(np.float32),
            os.path.join(OUTPUT_DIR, f"{base_name}_nbr.tif"),
            transform,
            src.crs,
            nodata_value=-9999
        )
        
        return {
            'file': filepath,
            'width': src.width,
            'height': src.height,
            'crs': src.crs,
            'bounds': src.bounds,
            'ndvi_range': [ndvi.min(), ndvi.max()],
            'nbr_range': [nbr.min(), nbr.max()]
        }

def main():
    print("=" * 60)
    print("SENTINEL-2 PREPROCESSING PIPELINE")
    print("=" * 60)
    
    files = find_sentinel2_files()
    print(f"\nFound {len(files)} Sentinel-2 scene(s):")
    for f in files:
        print(f"  {f}")
    
    if not files:
        print("\nNo Sentinel-2 files found. Run download_sentinel_test.py first.")
        return
    
    results = []
    for filepath in files:
        try:
            result = process_sentinel2_file(filepath)
            results.append(result)
        except Exception as e:
            print(f"  [ERROR] Failed to process: {e}")
    
    print("\n" + "=" * 60)
    print("SENTINEL-2 PREPROCESSING COMPLETE")
    print("=" * 60)
    
    print(f"\nProcessed {len(results)} scene(s):")
    for r in results:
        print(f"  {os.path.basename(r['file'])}")
        print(f"    Size: {r['width']}x{r['height']}, CRS: {r['crs']}")
        print(f"    NDVI: {r['ndvi_range'][0]:.4f} to {r['ndvi_range'][1]:.4f}")
        print(f"    NBR:  {r['nbr_range'][0]:.4f} to {r['nbr_range'][1]:.4f}")
    
    print(f"\nOutput directory: {OUTPUT_DIR}")

if __name__ == "__main__":
    main()
