import os
from pathlib import Path
import numpy as np
from sentinelhub import (
    SHConfig,
    SentinelHubRequest,
    DataCollection,
    MimeType,
    CRS,
    BBox,
    MosaickingOrder,
)
from dotenv import load_dotenv


# --------------------------------------------------
# 1. Load credentials
# --------------------------------------------------

load_dotenv()

client_id = os.getenv("SH_CLIENT_ID")
client_secret = os.getenv("SH_CLIENT_SECRET")

if not client_id or not client_secret:
    raise ValueError(
        "SH_CLIENT_ID or SH_CLIENT_SECRET is missing from .env"
    )


# --------------------------------------------------
# 2. Configure Copernicus Data Space
# --------------------------------------------------

config = SHConfig()

config.sh_client_id = client_id
config.sh_client_secret = client_secret

config.sh_base_url = "https://sh.dataspace.copernicus.eu"

config.sh_token_url = (
    "https://identity.dataspace.copernicus.eu/"
    "auth/realms/CDSE/protocol/openid-connect/token"
)


# --------------------------------------------------
# 3. Test area
# --------------------------------------------------
# Small area around Pauri Garhwal
#
# IMPORTANT:
# This is only a TEST.
# We are NOT downloading India yet.
# --------------------------------------------------

bbox = BBox(
    bbox=[
        78.55,
        30.05,
        78.65,
        30.15
    ],
    crs=CRS.WGS84
)


# --------------------------------------------------
# 4. Sentinel-2 L2A collection (CDSE endpoint)
# --------------------------------------------------

s2_l2a = DataCollection.SENTINEL2_L2A.define_from(
    "s2l2a",
    service_url=config.sh_base_url,
)

print(f"Using endpoint: {s2_l2a.service_url}")
#
# B04 = Red
# B08 = NIR
# B12 = SWIR
# SCL = Scene Classification
#
# We return four bands.
# --------------------------------------------------

evalscript = """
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

# --------------------------------------------------
# 5. Request Sentinel-2 L2A
# --------------------------------------------------

data_folder = Path(
    r"C:\Users\Nirek Jaiswal\Desktop\Prac\data\sentinel2\raw"
)
data_folder.mkdir(parents=True, exist_ok=True)

request = SentinelHubRequest(
    evalscript=evalscript,

    input_data=[
        SentinelHubRequest.input_data(
            data_collection=s2_l2a,

            time_interval=(
                "2024-04-01",
                "2024-05-31"
            ),

            mosaicking_order=MosaickingOrder.LEAST_CC,
        )
    ],

    responses=[
        SentinelHubRequest.output_response(
            "default",
            MimeType.TIFF
        )
    ],

    bbox=bbox,

    size=(1000, 1000),

    config=config,
    data_folder=str(data_folder),
)


# --------------------------------------------------
# 6. Download
# --------------------------------------------------

print("Requesting Sentinel-2 L2A data...")
print(f"BBox: {bbox}")
print(f"Time interval: 2024-04-01 to 2024-05-31")
print(f"Output folder: {data_folder}")

data = request.get_data(
    save_data=True
)

print("Download complete!")
print("Number of files:", len(data))

if data:
    arr = data[0]
    print("First result shape:", arr.shape)
    print("Data type:", type(arr))
    print("Dtype:", arr.dtype)

    if arr.dtype != np.float32:
        print("WARNING: Data is not FLOAT32. Converting...")
        arr = arr.astype(np.float32)

    b04 = arr[:, :, 0]
    b08 = arr[:, :, 1]
    b12 = arr[:, :, 2]

    print(f"\nBand value ranges:")
    print(f"  B04 (Red):     min={b04.min():.4f}, max={b04.max():.4f}")
    print(f"  B08 (NIR):     min={b08.min():.4f}, max={b08.max():.4f}")
    print(f"  B12 (SWIR):    min={b12.min():.4f}, max={b12.max():.4f}")

    ndvi = (b08 - b04) / (b08 + b04 + 1e-10)
    nbr = (b08 - b12) / (b08 + b12 + 1e-10)
    print(f"\nDerived indices:")
    print(f"  NDVI range: [{ndvi.min():.4f}, {ndvi.max():.4f}]")
    print(f"  NBR range:  [{nbr.min():.4f}, {nbr.max():.4f}]")

    print("\nData looks valid and usable for ML features.")
else:
    print("WARNING: No data returned. Check bbox, time interval, and credentials.")