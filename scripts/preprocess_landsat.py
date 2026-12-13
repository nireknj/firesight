"""
Landsat Preprocessing Pipeline
- Reproject Landsat scenes from UTM (EPSG:32644) to WGS84 (EPSG:4326)
- Convert thermal Band 10 DN to Celsius
- Extract surface reflectance bands (B4=Red, B5=NIR)
- Save processed rasters aligned to Uttarakhand grid
"""

import os
import numpy as np
import rasterio
from rasterio.warp import reproject, Resampling, calculate_default_transform
from rasterio.fill import fillnodata
import warnings
warnings.filterwarnings('ignore')

# Paths
LANDSAT_DIR = r"C:\Users\Nirek Jaiswal\Desktop\Prac\data\landsat"
OUTPUT_DIR = r"C:\Users\Nirek Jaiswal\Desktop\Prac\data\processed"
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Target CRS and bounds (match SRTM)
TARGET_CRS = "EPSG:4326"
UK_BOUNDS = {
    'west': 77.5,
    'east': 81.0,
    'south': 29.5,
    'north': 31.5
}

# Thermal conversion constants (from MTL metadata)
ST_MULT = 0.00341802
ST_ADD = 149.0

def get_landsat_scenes():
    """Get all Landsat scene directories."""
    scenes = []
    for entry in os.listdir(LANDSAT_DIR):
        full_path = os.path.join(LANDSAT_DIR, entry)
        if os.path.isdir(full_path) and entry.startswith("LC"):
            scenes.append(entry)
    return sorted(scenes)

def reproject_to_wgs84(src_path, output_path, target_bounds):
    """Reproject a raster from UTM to WGS84."""
    with rasterio.open(src_path) as src:
        # Calculate the transform for the target CRS
        dst_transform, dst_width, dst_height = calculate_default_transform(
            src.crs, TARGET_CRS, src.width, src.height, *src.bounds
        )
        
        # Create destination array
        dst_array = np.zeros((dst_height, dst_width), dtype=src.dtypes[0])
        
        # Reproject
        reproject(
            source=rasterio.band(src, 1),
            destination=dst_array,
            src_transform=src.transform,
            src_crs=src.crs,
            dst_transform=dst_transform,
            dst_crs=TARGET_CRS,
            resampling=Resampling.bilinear
        )
        
        # Save reprojected raster
        with rasterio.open(
            output_path,
            'w',
            driver='GTiff',
            height=dst_height,
            width=dst_width,
            count=1,
            dtype=src.dtypes[0],
            crs=TARGET_CRS,
            transform=dst_transform,
            nodata=0
        ) as dst:
            dst.write(dst_array, 1)
        
        return dst_array, dst_transform, dst_width, dst_height

def process_thermal_band(scene_dir, scene_name):
    """Process Landsat thermal Band 10."""
    print(f"\nProcessing thermal band (ST_B10) for {scene_name}...")
    
    # Find ST_B10 file
    st_file = os.path.join(scene_dir, f"{scene_name}_ST_B10.TIF")
    if not os.path.exists(st_file):
        print(f"  [SKIP] ST_B10 not found")
        return None
    
    # Reproject to WGS84
    temp_reproj = os.path.join(OUTPUT_DIR, f"{scene_name}_ST_B10_reproj.tif")
    st_array, transform, width, height = reproject_to_wgs84(st_file, temp_reproj, UK_BOUNDS)
    
    # Convert DN to Celsius
    # Handle no-data (0 in Landsat Level-2 ST product)
    mask = st_array == 0
    st_valid = st_array[~mask]
    
    if len(st_valid) > 0:
        # Convert to Kelvin: T_K = DN * mult + add
        temp_kelvin = st_array.astype(np.float32) * ST_MULT + ST_ADD
        # Convert to Celsius
        temp_celsius = temp_kelvin - 273.15
        
        # Set no-data back to 0
        temp_celsius[mask] = -9999
        
        print(f"  Reprojected shape: {width}x{height}")
        print(f"  Temperature range: {temp_celsius[~mask].min():.1f}C to {temp_celsius[~mask].max():.1f}C")
        
        # Save processed thermal
        output_path = os.path.join(OUTPUT_DIR, f"{scene_name}_thermal_celsius.tif")
        with rasterio.open(
            output_path,
            'w',
            driver='GTiff',
            height=height,
            width=width,
            count=1,
            dtype=rasterio.float32,
            crs=TARGET_CRS,
            transform=transform,
            nodata=-9999
        ) as dst:
            dst.write(temp_celsius, 1)
        
        print(f"  Saved: {output_path}")
        return output_path
    else:
        print(f"  [WARNING] No valid thermal data")
        return None

def process_reflectance_band(scene_dir, scene_name, band_num):
    """Process Landsat surface reflectance bands."""
    band_name = f"SR_B{band_num}"
    print(f"\nProcessing {band_name} for {scene_name}...")
    
    # Find band file
    band_file = os.path.join(scene_dir, f"{scene_name}_{band_name}.TIF")
    if not os.path.exists(band_file):
        print(f"  [SKIP] {band_name} not found")
        return None
    
    # Reproject to WGS84
    temp_reproj = os.path.join(OUTPUT_DIR, f"{scene_name}_{band_name}_reproj.tif")
    band_array, transform, width, height = reproject_to_wgs84(band_file, temp_reproj, UK_BOUNDS)
    
    # Scale to reflectance (0-1)
    # Landsat Level-2 SR is already scaled 0-10000, but check the actual range
    band_valid = band_array[band_array != 0]
    if len(band_valid) > 0:
        max_val = band_valid.max()
        if max_val > 1:
            # Scale from 0-10000 to 0-1
            band_float = band_array.astype(np.float32) / 10000.0
        else:
            band_float = band_array.astype(np.float32)
        
        # Set no-data
        band_float[band_array == 0] = -9999
        
        print(f"  Reprojected shape: {width}x{height}")
        print(f"  Reflectance range: {band_float[band_array != 0].min():.4f} to {band_float[band_array != 0].max():.4f}")
        
        # Save processed band
        output_path = os.path.join(OUTPUT_DIR, f"{scene_name}_{band_name}_wgs84.tif")
        with rasterio.open(
            output_path,
            'w',
            driver='GTiff',
            height=height,
            width=width,
            count=1,
            dtype=rasterio.float32,
            crs=TARGET_CRS,
            transform=transform,
            nodata=-9999
        ) as dst:
            dst.write(band_float, 1)
        
        print(f"  Saved: {output_path}")
        return output_path
    else:
        print(f"  [WARNING] No valid data")
        return None

def process_qa_band(scene_dir, scene_name):
    """Process QA_PIXEL quality band."""
    print(f"\nProcessing QA_PIXEL for {scene_name}...")
    
    qa_file = os.path.join(scene_dir, f"{scene_name}_QA_PIXEL.TIF")
    if not os.path.exists(qa_file):
        print(f"  [SKIP] QA_PIXEL not found")
        return None
    
    # Reproject to WGS84
    temp_reproj = os.path.join(OUTPUT_DIR, f"{scene_name}_QA_PIXEL_reproj.tif")
    qa_array, transform, width, height = reproject_to_wgs84(qa_file, temp_reproj, UK_BOUNDS)
    
    # Save processed QA
    output_path = os.path.join(OUTPUT_DIR, f"{scene_name}_QA_wgs84.tif")
    with rasterio.open(
        output_path,
        'w',
        driver='GTiff',
        height=height,
        width=width,
        count=1,
        dtype=qa_array.dtype,
        crs=TARGET_CRS,
        transform=transform,
        nodata=0
    ) as dst:
        dst.write(qa_array, 1)
    
    print(f"  Saved: {output_path}")
    return output_path

def main():
    print("=" * 60)
    print("LANDSAT PREPROCESSING PIPELINE")
    print("=" * 60)
    
    scenes = get_landsat_scenes()
    print(f"\nFound {len(scenes)} Landsat scenes:")
    for s in scenes:
        print(f"  {s}")
    
    for scene_name in scenes:
        scene_dir = os.path.join(LANDSAT_DIR, scene_name)
        print(f"\n{'=' * 60}")
        print(f"Processing: {scene_name}")
        print(f"{'=' * 60}")
        
        # Process thermal
        process_thermal_band(scene_dir, scene_name)
        
        # Process reflectance bands
        process_reflectance_band(scene_dir, scene_name, 4)  # Red
        process_reflectance_band(scene_dir, scene_name, 5)  # NIR
        
        # Process QA
        process_qa_band(scene_dir, scene_name)
    
    print("\n" + "=" * 60)
    print("LANDSAT PREPROCESSING COMPLETE")
    print("=" * 60)
    print(f"\nOutput directory: {OUTPUT_DIR}")
    print(f"Files generated:")
    
    output_files = [f for f in os.listdir(OUTPUT_DIR) if 'LC' in f]
    for f in sorted(output_files):
        filepath = os.path.join(OUTPUT_DIR, f)
        size_mb = os.path.getsize(filepath) / (1024 * 1024)
        print(f"  {f} ({size_mb:.1f} MB)")

if __name__ == "__main__":
    main()
