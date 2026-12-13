"""
OpenStreetMap Road Data Downloader
- Downloads Uttarakhand road network from Overpass API
- Rasterizes roads onto 100m grid
- Computes Euclidean distance transform
- Updates feature grid with real dist_to_road values
"""

import os
import json
import numpy as np
import rasterio
from rasterio.transform import from_bounds
import requests
import warnings
warnings.filterwarnings('ignore')

# Paths
OSM_DIR = r"C:\Users\Nirek Jaiswal\Desktop\Prac\data\raw\osm"
OUTPUT_DIR = r"C:\Users\Nirek Jaiswal\Desktop\Prac\data\features"
PROCESSED_DIR = r"C:\Users\Nirek Jaiswal\Desktop\Prac\data\processed"
os.makedirs(OSM_DIR, exist_ok=True)

# Uttarakhand bounds
TARGET_BOUNDS = {
    'west': 77.5,
    'east': 81.0,
    'south': 29.5,
    'north': 31.5
}
GRID_SIZE_M = 100

def download_osm_roads():
    """Download Uttarakhand road network from Overpass API."""
    print("=" * 60)
    print("DOWNLOADING OPENSTREETMAP ROAD DATA")
    print("=" * 60)
    
    output_path = os.path.join(OSM_DIR, "uttarakhand_roads.geojson")
    
    # Check if already downloaded
    if os.path.exists(output_path):
        print(f"[SKIP] Already downloaded: {output_path}")
        return output_path
    
    print("\nQuerying Overpass API for Uttarakhand roads...")
    
    # Overpass QL query for Uttarakhand roads
    # Using bbox instead of area for reliability
    query = f"""
    [out:json];
    (
      way["highway"]({TARGET_BOUNDS['south']},{TARGET_BOUNDS['west']},{TARGET_BOUNDS['north']},{TARGET_BOUNDS['east']});
    );
    out body;
    >;
    out skel qt;
    """
    
    overpass_url = "https://overpass-api.de/api/interpreter"
    
    # Overpass QL query for Uttarakhand roads using bbox
    # Filter for major roads only to reduce data size
    query = f"""
    [out:json];
    (
      way["highway"~"^(primary|secondary|tertiary|trunk|residential|service|unclassified)$"]({TARGET_BOUNDS['south']},{TARGET_BOUNDS['west']},{TARGET_BOUNDS['north']},{TARGET_BOUNDS['east']});
    );
    out body;
    >;
    out skel qt;
    """
    
    overpass_url = "https://overpass-api.de/api/interpreter"
    
    try:
        # Try GET request with URL parameter
        params = {"data": query}
        headers = {"Accept": "application/json", "User-Agent": "FireSight/1.0"}
        response = requests.get(
            overpass_url,
            params=params,
            headers=headers,
            timeout=120
        )
        print(f"  Response status: {response.status_code}")
        if response.status_code != 200:
            print(f"  Response: {response.text[:500]}")
        response.raise_for_status()
        
        data = response.json()
        
        # Check if we got elements
        elements = data.get("elements", [])
        print(f"  Total elements in response: {len(elements)}")
        
        # Count ways with geometry
        ways_with_geom = [e for e in elements if e.get("type") == "way" and "geometry" in e]
        print(f"  Ways with geometry: {len(ways_with_geom)}")
        
        if len(elements) == 0:
            print("  [WARNING] No elements returned, trying simpler query...")
            # Fallback: try without geometry requirement
            query_simple = f"""
            [out:json];
            way["highway"]({TARGET_BOUNDS['south']},{TARGET_BOUNDS['west']},{TARGET_BOUNDS['north']},{TARGET_BOUNDS['east']});
            out body;
            """
            response = requests.get(overpass_url, params={"data": query_simple}, headers=headers, timeout=120)
            data = response.json()
            elements = data.get("elements", [])
            print(f"  Fallback query returned: {len(elements)} elements")
        
        # Save as GeoJSON
        features = []
        for element in elements:
            if element.get("type") == "way":
                # If geometry is already in the element, use it
                if "geometry" in element:
                    coords = [(node["lon"], node["lat"]) for node in element["geometry"]]
                elif "nodes" in element:
                    # Need to look up node coordinates from the nodes list
                    node_ids = element["nodes"]
                    node_map = {e["id"]: (e["lon"], e["lat"]) 
                               for e in elements if e.get("type") == "node"}
                    coords = [node_map.get(nid, (0, 0)) for nid in node_ids]
                    coords = [(lon, lat) for lon, lat in coords if lon != 0 and lat != 0]
                else:
                    continue
                
                if len(coords) < 2:
                    continue
                
                features.append({
                    "type": "Feature",
                    "properties": {
                        "id": element.get("id"),
                        "highway": element.get("tags", {}).get("highway", "unknown"),
                        "name": element.get("tags", {}).get("name", ""),
                    },
                    "geometry": {
                        "type": "LineString",
                        "coordinates": coords
                    }
                })
        
        geojson = {
            "type": "FeatureCollection",
            "features": features
        }
        
        with open(output_path, 'w') as f:
            json.dump(geojson, f)
        
        print(f"  [OK] Downloaded {len(features)} road segments")
        print(f"  Saved: {output_path}")
        
        return output_path
        
    except Exception as e:
        print(f"  [ERROR] Failed to download: {e}")
        return None

def rasterize_roads(geojson_path, target_shape, target_transform):
    """Rasterize road vectors onto a binary grid."""
    print("\nRasterizing roads to 100m grid...")
    
    if not os.path.exists(geojson_path):
        print("  [ERROR] GeoJSON file not found")
        return None
    
    with open(geojson_path) as f:
        geojson = json.load(f)
    
    features = geojson.get("features", [])
    print(f"  Processing {len(features)} road segments...")
    
    # Create binary road raster
    road_raster = np.zeros(target_shape, dtype=np.uint8)
    
    height, width = target_shape
    
    for feature in features:
        if feature["geometry"]["type"] != "LineString":
            continue
        
        coords = feature["geometry"]["coordinates"]
        
        # Convert lon/lat to pixel coordinates
        pixel_coords = []
        for lon, lat in coords:
            # Check bounds
            if not (TARGET_BOUNDS['west'] <= lon <= TARGET_BOUNDS['east'] and
                    TARGET_BOUNDS['south'] <= lat <= TARGET_BOUNDS['north']):
                continue
            
            # Transform to pixel indices
            px = int((lon - TARGET_BOUNDS['west']) / (GRID_SIZE_M / 111000.0))
            py = int((TARGET_BOUNDS['north'] - lat) / (GRID_SIZE_M / 111000.0))
            
            if 0 <= px < width and 0 <= py < height:
                pixel_coords.append((px, py))
        
        # Draw line segments
        for i in range(len(pixel_coords) - 1):
            x0, y0 = pixel_coords[i]
            x1, y1 = pixel_coords[i + 1]
            
            # Bresenham's line algorithm
            dx = abs(x1 - x0)
            dy = abs(y1 - y0)
            sx = 1 if x0 < x1 else -1
            sy = 1 if y0 < y1 else -1
            err = dx - dy
            
            while True:
                if 0 <= x0 < width and 0 <= y0 < height:
                    road_raster[y0, x0] = 1
                
                if x0 == x1 and y0 == y1:
                    break
                
                e2 = 2 * err
                if e2 > -dy:
                    err -= dy
                    x0 += sx
                if e2 < dx:
                    err += dx
                    y0 += sy
    
    road_pixels = np.sum(road_raster)
    print(f"  Rasterized {road_pixels:,} road pixels")
    
    return road_raster

def compute_distance_to_road(road_raster):
    """Compute Euclidean distance transform from roads."""
    print("\nComputing distance to road...")
    
    from scipy.ndimage import distance_transform_edt
    
    # Compute distance transform (in pixels)
    distance_pixels = distance_transform_edt(road_raster == 0)
    
    # Convert to meters (each pixel = 100m)
    distance_meters = distance_pixels * GRID_SIZE_M
    
    # Convert to kilometers
    distance_km = distance_meters / 1000.0
    
    print(f"  Distance range: {distance_km.min():.2f} km to {distance_km.max():.2f} km")
    print(f"  Mean distance: {distance_km.mean():.2f} km")
    
    # Normalize to 0-1 for ML
    max_dist = distance_km.max()
    if max_dist > 0:
        distance_norm = distance_km / max_dist
    else:
        distance_norm = distance_km
    
    return distance_norm, distance_km

def update_feature_grid(distance_norm):
    """Update the feature grid with real dist_to_road values."""
    print("\nUpdating feature grid...")
    
    # Load existing feature grid
    feature_path = os.path.join(OUTPUT_DIR, "uttarakhand_features_100m_v2.tif")
    
    if not os.path.exists(feature_path):
        print("  [ERROR] Feature grid not found. Run rebuild_feature_grid.py first.")
        return
    
    with rasterio.open(feature_path) as src:
        features = src.read()
        profile = src.profile
    
    # Update dist_to_road channel (index 9)
    features[9, :, :] = distance_norm
    
    # Save updated grid
    output_path = os.path.join(OUTPUT_DIR, "uttarakhand_features_100m_v3.tif")
    
    with rasterio.open(output_path, 'w', **profile) as dst:
        dst.write(features)
    
    print(f"  Updated dist_to_road feature")
    print(f"  Saved: {output_path}")
    
    # Also save numpy
    np_path = os.path.join(OUTPUT_DIR, "uttarakhand_features_100m_v3.npy")
    np.save(np_path, features)
    print(f"  Saved: {np_path}")

def save_intermediate_rasters(road_raster, distance_norm, distance_km):
    """Save intermediate rasters for inspection."""
    print("\nSaving intermediate rasters...")
    
    height, width = road_raster.shape
    pixel_size_deg = GRID_SIZE_M / 111000.0
    transform = rasterio.Affine(
        pixel_size_deg, 0, TARGET_BOUNDS['west'],
        0, -pixel_size_deg, TARGET_BOUNDS['north']
    )
    
    # Save road raster
    road_path = os.path.join(OUTPUT_DIR, "uttarakhand_roads.tif")
    with rasterio.open(
        road_path, 'w',
        driver='GTiff', height=height, width=width,
        count=1, dtype=np.uint8,
        crs='EPSG:4326', transform=transform,
        nodata=0
    ) as dst:
        dst.write(road_raster, 1)
    print(f"  Saved: uttarakhand_roads.tif")
    
    # Save distance raster
    dist_path = os.path.join(OUTPUT_DIR, "uttarakhand_dist_to_road.tif")
    with rasterio.open(
        dist_path, 'w',
        driver='GTiff', height=height, width=width,
        count=1, dtype=np.float32,
        crs='EPSG:4326', transform=transform,
        nodata=-9999
    ) as dst:
        dst.write(distance_km, 1)
    print(f"  Saved: uttarakhand_dist_to_road.tif")

def main():
    print("=" * 60)
    print("OPENSTREETMAP ROAD DATA PIPELINE")
    print("=" * 60)
    
    # Download OSM data
    geojson_path = download_osm_roads()
    
    if not geojson_path:
        print("\n[ERROR] Failed to download OSM data. Exiting.")
        return
    
    # Define target grid
    pixel_size_deg = GRID_SIZE_M / 111000.0
    width = int((TARGET_BOUNDS['east'] - TARGET_BOUNDS['west']) / pixel_size_deg)
    height = int((TARGET_BOUNDS['north'] - TARGET_BOUNDS['south']) / pixel_size_deg)
    target_shape = (height, width)
    target_transform = rasterio.Affine(
        pixel_size_deg, 0, TARGET_BOUNDS['west'],
        0, -pixel_size_deg, TARGET_BOUNDS['north']
    )
    
    # Rasterize roads
    road_raster = rasterize_roads(geojson_path, target_shape, target_transform)
    
    if road_raster is None:
        print("\n[ERROR] Failed to rasterize roads. Exiting.")
        return
    
    # Compute distance transform
    distance_norm, distance_km = compute_distance_to_road(road_raster)
    
    # Save intermediate rasters
    save_intermediate_rasters(road_raster, distance_norm, distance_km)
    
    # Update feature grid
    update_feature_grid(distance_norm)
    
    print("\n" + "=" * 60)
    print("OSM ROAD PIPELINE COMPLETE")
    print("=" * 60)
    print(f"\nOutput files:")
    print(f"  {OSM_DIR}/uttarakhand_roads.geojson")
    print(f"  {OUTPUT_DIR}/uttarakhand_roads.tif")
    print(f"  {OUTPUT_DIR}/uttarakhand_dist_to_road.tif")
    print(f"  {OUTPUT_DIR}/uttarakhand_features_100m_v3.tif")
    print(f"\nThe feature grid has been updated with real distance-to-road values.")

if __name__ == "__main__":
    main()
