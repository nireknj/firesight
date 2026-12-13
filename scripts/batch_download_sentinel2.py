"""
Batch Sentinel-2 Downloader for Uttarakhand
Downloads multiple scenes across different AOIs to build NDVI/NBR coverage.
Uses the working CDSE Process API configuration from download_sentinel_test.py.
"""

import os
from pathlib import Path
from sentinelhub import (
    SHConfig,
    SentinelHubRequest,
    DataCollection,
    MimeType,
    CRS,
    BBox,
)
from dotenv import load_dotenv
import time

# Load environment variables
load_dotenv()

client_id = os.getenv("SH_CLIENT_ID")
client_secret = os.getenv("SH_CLIENT_SECRET")

if not client_id or not client_secret:
    raise ValueError("SH_CLIENT_ID or SH_CLIENT_SECRET is missing from .env")

# Configure CDSE
config = SHConfig()
config.sh_client_id = client_id
config.sh_client_secret = client_secret
config.sh_base_url = "https://sh.dataspace.copernicus.eu"
config.sh_token_url = (
    "https://identity.dataspace.copernicus.eu/"
    "auth/realms/CDSE/protocol/openid-connect/token"
)

# Define AOIs across Uttarakhand (10km x 10km each)
# Format: (name, west, south, east, north)
UTTARAKHAND_AOIS = [
    ("pauri_central", 78.55, 30.05, 78.65, 30.15),      # Pauri Garhwal (already have)
    ("nainital", 79.45, 29.35, 79.55, 29.45),           # Nainital district
    ("almora", 79.65, 29.55, 79.75, 29.65),             # Almora district
    ("tehri", 78.45, 30.35, 78.55, 30.45),              # Tehri Garhwal
    ("chamoli", 79.65, 30.35, 79.75, 30.45),            # Chamoli district
    ("pithoragarh", 80.05, 29.85, 80.15, 29.95),        # Pithoragarh district
    ("dehradun", 77.85, 30.25, 77.95, 30.35),           # Dehradun district
    ("uttarkashi", 78.85, 30.85, 78.95, 30.95),         # Uttarkashi district
    ("bageshwar", 79.85, 29.75, 79.95, 29.85),          # Bageshwar district
    ("rudraprayag", 78.95, 30.15, 79.05, 30.25),        # Rudraprayag district
]

# Time window: dry season 2024
TIME_INTERVAL = ("2024-03-01", "2024-06-30")

# Evalscript: B04, B08, B12
EVALSCRIPT = """
//VERSION=3
function setup() {
    return {
        input: ["B04", "B08", "B12"],
        output: {bands: 3}
    };
}

function evaluatePixel(sample) {
    return [sample.B04, sample.B08, sample.B12];
}
"""

# Output directory
OUTPUT_DIR = Path(r"C:\Users\Nirek Jaiswal\Desktop\Prac\data\sentinel2\raw")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Configure data collection
s2_l2a = DataCollection.SENTINEL2_L2A.define_from(
    "s2l2a",
    service_url=config.sh_base_url,
)

def download_scene(aoi_name, bbox):
    """Download a single Sentinel-2 scene for the given AOI."""
    print(f"\n[{aoi_name}] Requesting Sentinel-2 L2A...")
    print(f"  BBox: {bbox}")
    
    request = SentinelHubRequest(
        evalscript=EVALSCRIPT,
        input_data=[
            SentinelHubRequest.input_data(
                data_collection=s2_l2a,
                time_interval=TIME_INTERVAL,
            )
        ],
        responses=[
            SentinelHubRequest.output_response("default", MimeType.TIFF)
        ],
        bbox=bbox,
        size=(1000, 1000),
        config=config,
        data_folder=str(OUTPUT_DIR),
    )
    
    try:
        data = request.get_data(save_data=True)
        
        if data and len(data) > 0:
            print(f"  [OK] Downloaded: shape={data[0].shape}, dtype={data[0].dtype}")
            return True
        else:
            print(f"  [WARNING] No data returned")
            return False
    except Exception as e:
        print(f"  [ERROR] {e}")
        return False

def main():
    print("=" * 60)
    print("BATCH SENTINEL-2 DOWNLOADER")
    print(f"Target: {len(UTTARAKHAND_AOIS)} AOIs across Uttarakhand")
    print("=" * 60)
    
    success_count = 0
    for i, (aoi_name, west, south, east, north) in enumerate(UTTARAKHAND_AOIS, 1):
        print(f"\n[{i}/{len(UTTARAKHAND_AOIS)}] {aoi_name}")
        
        bbox = BBox(
            bbox=[west, south, east, north],
            crs=CRS.WGS84
        )
        
        if download_scene(aoi_name, bbox):
            success_count += 1
        
        # Small delay to avoid rate limiting
        if i < len(UTTARAKHAND_AOIS):
            time.sleep(1)
    
    print("\n" + "=" * 60)
    print("DOWNLOAD COMPLETE")
    print("=" * 60)
    print(f"Success: {success_count}/{len(UTTARAKHAND_AOIS)} scenes")
    
    if success_count > 0:
        print(f"\nNext step: Run preprocess_sentinel2.py to generate NDVI/NBR for all scenes")

if __name__ == "__main__":
    main()
