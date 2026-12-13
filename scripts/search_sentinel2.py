from pystac_client import Client
import pandas as pd

# --------------------------------------------------
# 1. Connect to Copernicus STAC
# --------------------------------------------------

catalog_url = "https://stac.dataspace.copernicus.eu/v1/"

catalog = Client.open(catalog_url)

print("Connected to Copernicus STAC!")

india_bbox = [
    68.0,   # west
    6.0,    # south
    97.5,   # east
    37.0    # north
]

search = catalog.search(
    collections=["sentinel-2-l2a"],
    bbox=india_bbox,
    datetime="2024-02-01/2024-06-30",
    query={
        "eo:cloud_cover": {
            "lte": 20
        }
    },
    max_items=100
)

items = list(search.items())

print("Number of scenes found:", len(items))
results = []

for item in items:
    results.append({
        "id": item.id,
        "date": item.datetime,
        "cloud_cover": item.properties.get("eo:cloud_cover"),
        "platform": item.properties.get("platform"),
        "orbit": item.properties.get("sat:relative_orbit"),
    })

df = pd.DataFrame(results)

df.to_csv(
    "data/sentinel-2/search_results/sentinel2_india_2024.csv",
    index=False
)

print(df.head())
print("\nSaved:", len(df), "records")