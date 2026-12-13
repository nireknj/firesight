"""
Historical Fire Frequency Grid
- Aggregates MODIS FIRMS fire points into the 100m Uttarakhand grid
- Creates a fire frequency raster: count of historical fires per grid cell
- Saves as a GeoTIFF and numpy array for ML features
"""

import os
import csv
import numpy as np
import rasterio
from rasterio.warp import transform_bounds
import warnings
warnings.filterwarnings('ignore')

# Paths
FIRMS_CSV = r"C:\Users\Nirek Jaiswal\Desktop\Prac\data\raw\MODIS_FIRMS.csv"
FEATURES_DIR = r"C:\Users\Nirek Jaiswal\Desktop\Prac\data\features"
OUTPUT_DIR = r"C:\Users\Nirek Jaiswal\Desktop\Prac\data\features"

# Target grid (must match feature grid)
TARGET_BOUNDS = {
    'west': 77.5,
    'east': 81.0,
    'south': 29.5,
    'north': 31.5
}
GRID_SIZE_M = 100

# Filter to Uttarakhand only
UK_LAT_MIN, UK_LAT_MAX = 29.5, 31.5
UK_LON_MIN, UK_LON_MAX = 77.5, 81.0

def load_firms_data():
    """Load MODIS FIRMS CSV and filter to Uttarakhand."""
    print("Loading MODIS FIRMS data...")
    
    fires = []
    with open(FIRMS_CSV, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            try:
                lat = float(row['latitude'])
                lon = float(row['longitude'])
                
                # Filter to Uttarakhand bounds
                if UK_LAT_MIN <= lat <= UK_LAT_MAX and UK_LON_MIN <= lon <= UK_LON_MAX:
                    fires.append({
                        'lat': lat,
                        'lon': lon,
                        'date': row['acq_date'],
                        'confidence': row['confidence'],
                        'frp': float(row['frp']) if row['frp'] else 0
                    })
            except (ValueError, KeyError):
                continue
    
    print(f"  Total FIRMS records: loaded")
    print(f"  Uttarakhand fires: {len(fires):,}")
    return fires

def latlon_to_grid(lat, lon):
    """Convert lat/lon to grid indices."""
    pixel_size_deg = GRID_SIZE_M / 111000.0
    
    # Calculate grid indices
    x = int((lon - TARGET_BOUNDS['west']) / pixel_size_deg)
    y = int((TARGET_BOUNDS['north'] - lat) / pixel_size_deg)
    
    return x, y

def build_fire_frequency_grid(fires):
    """Build fire frequency grid from fire points."""
    print("\nBuilding fire frequency grid...")
    
    pixel_size_deg = GRID_SIZE_M / 111000.0
    width = int((TARGET_BOUNDS['east'] - TARGET_BOUNDS['west']) / pixel_size_deg)
    height = int((TARGET_BOUNDS['north'] - TARGET_BOUNDS['south']) / pixel_size_deg)
    
    print(f"  Grid size: {width} x {height} pixels")
    
    # Initialize grid
    fire_count = np.zeros((height, width), dtype=np.float32)
    fire_frp = np.zeros((height, width), dtype=np.float32)
    
    # Count fires per grid cell
    placed = 0
    skipped = 0
    
    for fire in fires:
        x, y = latlon_to_grid(fire['lat'], fire['lon'])
        
        # Check bounds
        if 0 <= x < width and 0 <= y < height:
            fire_count[y, x] += 1
            fire_frp[y, x] += fire['frp']
            placed += 1
        else:
            skipped += 1
    
    print(f"  Fires placed in grid: {placed:,}")
    print(f"  Fires skipped (out of bounds): {skipped:,}")
    print(f"  Total fire count grid sum: {fire_count.sum():.0f}")
    print(f"  Total FRP grid sum: {fire_frp.sum():.2f} MW")
    
    # Normalize to 0-1
    max_count = fire_count.max()
    if max_count > 0:
        fire_freq_norm = fire_count / max_count
    else:
        fire_freq_norm = fire_count
    
    print(f"  Max fires per cell: {max_count:.0f}")
    print(f"  Fire frequency range: {fire_freq_norm.min():.4f} to {fire_freq_norm.max():.4f}")
    
    return fire_count, fire_freq_norm, fire_frp, width, height

def save_grids(fire_count, fire_freq_norm, fire_frp, width, height):
    """Save fire frequency grids to GeoTIFF and numpy."""
    print("\nSaving fire frequency grids...")
    
    pixel_size_deg = GRID_SIZE_M / 111000.0
    transform = rasterio.Affine(
        pixel_size_deg, 0, TARGET_BOUNDS['west'],
        0, -pixel_size_deg, TARGET_BOUNDS['north']
    )
    
    # Save fire count
    count_path = os.path.join(OUTPUT_DIR, "uttarakhand_fire_count.tif")
    with rasterio.open(
        count_path,
        'w',
        driver='GTiff',
        height=height,
        width=width,
        count=1,
        dtype=np.float32,
        crs='EPSG:4326',
        transform=transform,
        nodata=-9999
    ) as dst:
        dst.write(fire_count, 1)
    print(f"  Saved: uttarakhand_fire_count.tif")
    
    # Save normalized frequency
    freq_path = os.path.join(OUTPUT_DIR, "uttarakhand_fire_frequency.tif")
    with rasterio.open(
        freq_path,
        'w',
        driver='GTiff',
        height=height,
        width=width,
        count=1,
        dtype=np.float32,
        crs='EPSG:4326',
        transform=transform,
        nodata=-9999
    ) as dst:
        dst.write(fire_freq_norm, 1)
    print(f"  Saved: uttarakhand_fire_frequency.tif")
    
    # Save FRP
    frp_path = os.path.join(OUTPUT_DIR, "uttarakhand_fire_frp.tif")
    with rasterio.open(
        frp_path,
        'w',
        driver='GTiff',
        height=height,
        width=width,
        count=1,
        dtype=np.float32,
        crs='EPSG:4326',
        transform=transform,
        nodata=-9999
    ) as dst:
        dst.write(fire_frp, 1)
    print(f"  Saved: uttarakhand_fire_frp.tif")
    
    # Save numpy
    np_path = os.path.join(OUTPUT_DIR, "uttarakhand_fire_frequency.npy")
    np.save(np_path, fire_freq_norm)
    print(f"  Saved: uttarakhand_fire_frequency.npy")

def main():
    print("=" * 60)
    print("HISTORICAL FIRE FREQUENCY GRID")
    print("=" * 60)
    
    # Load FIRMS data
    fires = load_firms_data()
    
    if not fires:
        print("\n[ERROR] No fires found in Uttarakhand bounds")
        return
    
    # Build grid
    fire_count, fire_freq_norm, fire_frp, width, height = build_fire_frequency_grid(fires)
    
    # Save grids
    save_grids(fire_count, fire_freq_norm, fire_frp, width, height)
    
    # Summary
    print("\n" + "=" * 60)
    print("FIRE FREQUENCY GRID SUMMARY")
    print("=" * 60)
    print(f"\nGrid: {width} x {height} pixels ({GRID_SIZE_M}m)")
    print(f"Total cells: {width * height:,}")
    print(f"Cells with fires: {np.sum(fire_count > 0):,}")
    print(f"Fire frequency: {fire_freq_norm.min():.4f} to {fire_freq_norm.max():.4f}")
    print(f"\nOutput files:")
    print(f"  {OUTPUT_DIR}/uttarakhand_fire_count.tif")
    print(f"  {OUTPUT_DIR}/uttarakhand_fire_frequency.tif")
    print(f"  {OUTPUT_DIR}/uttarakhand_fire_frp.tif")
    print(f"  {OUTPUT_DIR}/uttarakhand_fire_frequency.npy")

if __name__ == "__main__":
    main()
