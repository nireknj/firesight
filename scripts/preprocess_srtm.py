"""
SRTM Preprocessing Pipeline
- Merge all Uttarakhand SRTM tiles into a single DEM
- Handle no-data voids by interpolation
- Derive slope and aspect from the merged DEM
- Save processed rasters for simulation use
"""

import os
import numpy as np
import rasterio
from rasterio.merge import merge
from rasterio.warp import reproject, Resampling, calculate_default_transform
from rasterio.fill import fillnodata
import warnings
warnings.filterwarnings('ignore')

# Paths
SRTM_DIR = r"C:\Users\Nirek Jaiswal\Desktop\Prac\data\srtm"
OUTPUT_DIR = r"C:\Users\Nirek Jaiswal\Desktop\Prac\data\processed"
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Uttarakhand bounds in WGS84
UK_BOUNDS = {
    'west': 77.5,
    'east': 81.0,
    'south': 29.5,
    'north': 31.5
}

def get_srtm_files():
    """Get Uttarakhand-relevant SRTM tile file paths."""
    all_files = []
    for f in os.listdir(SRTM_DIR):
        if f.endswith('.tif'):
            all_files.append(os.path.join(SRTM_DIR, f))
    
    # Filter to Uttarakhand-relevant tiles only
    # Exclude n28_e080 (outside Uttarakhand)
    uk_files = [f for f in all_files if 'n28_e080' not in f]
    
    print(f"Filtered to {len(uk_files)} Uttarakhand tiles (excluded n28_e080)")
    return sorted(uk_files)

def merge_srtm_tiles(files):
    """Merge SRTM tiles into a single raster covering Uttarakhand."""
    print("Merging SRTM tiles...")
    
    # Open all files
    src_files = [rasterio.open(f) for f in files]
    
    try:
        # Merge tiles
        merged_data, merged_transform = merge(src_files, method='first')
        
        # Get the CRS from the first file
        crs = src_files[0].crs
        
        print(f"  Merged shape: {merged_data.shape}")
        print(f"  CRS: {crs}")
        print(f"  Transform: {merged_transform}")
        
        return merged_data, merged_transform, crs
    finally:
        for src in src_files:
            src.close()

def handle_nodata(data, transform, nodata_value=-32767):
    """Fill no-data voids by interpolation."""
    print("Handling no-data voids...")
    
    # Create mask for no-data
    mask = data == nodata_value
    nodata_count = np.sum(mask)
    total_pixels = data.size
    
    print(f"  No-data pixels: {nodata_count:,} ({nodata_count/total_pixels*100:.2f}%)")
    
    if nodata_count > 0:
        # Use rasterio.fill.fillnodata with numpy array
        filled = fillnodata(
            data,
            mask=mask,
            max_search_distance=100,
            smoothing_iterations=0
        )
        
        # Check results
        filled_nodata = np.sum(filled == nodata_value)
        print(f"  After filling: {filled_nodata:,} no-data pixels")
        
        return filled
    else:
        print("  No no-data voids found")
        return data

def derive_slope_aspect(dem_data, transform):
    """Derive slope and aspect from DEM using numpy gradients."""
    print("Deriving slope and aspect...")
    
    # Get pixel size in degrees
    pixel_size_x = transform.a  # degrees per pixel (x)
    pixel_size_y = abs(transform.e)  # degrees per pixel (y)
    
    # Convert to meters (approximate at this latitude)
    # 1 degree ≈ 111 km at equator, varies with latitude
    # For Uttarakhand (~30°N), 1° lat ≈ 111 km, 1° lon ≈ 96 km
    meters_per_pixel_x = pixel_size_x * 111000 * np.cos(np.radians(30))
    meters_per_pixel_y = pixel_size_y * 111000
    
    print(f"  Pixel size: {pixel_size_x:.6f}° x {pixel_size_y:.6f}°")
    print(f"  Approx: {meters_per_pixel_x:.1f}m x {meters_per_pixel_y:.1f}m")
    
    # Calculate gradients
    dy, dx = np.gradient(dem_data, meters_per_pixel_y, meters_per_pixel_x)
    
    # Slope in degrees
    slope = np.arctan(np.sqrt(dx**2 + dy**2)) * 180 / np.pi
    
    # Aspect in degrees (0-360, 0 = north, 90 = east)
    aspect = np.arctan2(-dx, dy) * 180 / np.pi
    aspect = np.where(aspect < 0, aspect + 360, aspect)
    
    print(f"  Slope range: {slope.min():.1f}° - {slope.max():.1f}°")
    print(f"  Aspect range: {aspect.min():.1f}° - {aspect.max():.1f}°")
    
    return slope, aspect

def save_raster(data, output_path, transform, crs, nodata_value=None):
    """Save raster to GeoTIFF."""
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
    print(f"  Saved: {output_path}")

def main():
    print("=" * 60)
    print("SRTM PREPROCESSING PIPELINE")
    print("=" * 60)
    
    # Get SRTM files
    files = get_srtm_files()
    print(f"\nFound {len(files)} SRTM tiles:")
    for f in files:
        print(f"  {os.path.basename(f)}")
    
    # Merge tiles
    merged_data, merged_transform, crs = merge_srtm_tiles(files)
    
    # Handle no-data voids
    filled_data = handle_nodata(merged_data[0], merged_transform, nodata_value=-32767)
    
    # Crop to Uttarakhand bounds
    print("\nCropping to Uttarakhand bounds...")
    with rasterio.open(
        os.path.join(OUTPUT_DIR, "temp_merged.tif"),
        'w',
        driver='GTiff',
        height=filled_data.shape[0],
        width=filled_data.shape[1],
        count=1,
        dtype=filled_data.dtype,
        crs='EPSG:4326',
        transform=merged_transform,
        nodata=-32767
    ) as dst:
        dst.write(filled_data, 1)
    
    # Read back and crop
    with rasterio.open(os.path.join(OUTPUT_DIR, "temp_merged.tif")) as src:
        # Get window for Uttarakhand bounds
        from rasterio.windows import from_bounds
        window = from_bounds(
            UK_BOUNDS['west'],
            UK_BOUNDS['south'],
            UK_BOUNDS['east'],
            UK_BOUNDS['north'],
            src.transform
        )
        
        # Read cropped data
        cropped_data = src.read(1, window=window)
        cropped_transform = src.window_transform(window)
        cropped_shape = cropped_data.shape
        
        print(f"  Cropped shape: {cropped_shape}")
        print(f"  Cropped bounds: {UK_BOUNDS}")
    
    # Remove temp file
    os.remove(os.path.join(OUTPUT_DIR, "temp_merged.tif"))
    
    # Save merged DEM
    print("\nSaving processed DEM...")
    save_raster(
        cropped_data,
        os.path.join(OUTPUT_DIR, "uttarakhand_dem.tif"),
        cropped_transform,
        rasterio.crs.CRS.from_epsg(4326),
        nodata_value=-32767
    )
    
    # Derive slope and aspect
    slope, aspect = derive_slope_aspect(cropped_data, cropped_transform)
    
    # Save slope
    print("\nSaving slope...")
    save_raster(
        slope.astype(np.float32),
        os.path.join(OUTPUT_DIR, "uttarakhand_slope.tif"),
        cropped_transform,
        rasterio.crs.CRS.from_epsg(4326)
    )
    
    # Save aspect
    print("\nSaving aspect...")
    save_raster(
        aspect.astype(np.float32),
        os.path.join(OUTPUT_DIR, "uttarakhand_aspect.tif"),
        cropped_transform,
        rasterio.crs.CRS.from_epsg(4326)
    )
    
    print("\n" + "=" * 60)
    print("SRTM PREPROCESSING COMPLETE")
    print("=" * 60)
    print(f"\nOutput files:")
    print(f"  1. {OUTPUT_DIR}/uttarakhand_dem.tif")
    print(f"  2. {OUTPUT_DIR}/uttarakhand_slope.tif")
    print(f"  3. {OUTPUT_DIR}/uttarakhand_aspect.tif")
    print(f"\nGrid size: {cropped_shape[1]} x {cropped_shape[0]} pixels")
    print(f"Resolution: ~30m per pixel")
    print(f"Coverage: Uttarakhand (77.5-81.0E, 29.5-31.5N)")

if __name__ == "__main__":
    main()
