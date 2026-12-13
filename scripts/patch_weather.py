"""
Patch Feature Grid with Spatially Varying Weather
- Loads v3 feature grid
- Fetches weather from multiple points across Uttarakhand
- Updates wind_speed and humidity channels
- Saves as v4
"""
import os
import numpy as np
import rasterio
from rasterio.warp import transform_bounds
import requests
from dotenv import load_dotenv
import warnings
warnings.filterwarnings('ignore')

load_dotenv()

FEATURES_DIR = r"C:\Users\Nirek Jaiswal\Desktop\Prac\data\features"
OUTPUT_DIR = FEATURES_DIR

TARGET_BOUNDS = {
    'west': 77.5, 'east': 81.0,
    'south': 29.5, 'north': 31.5
}
GRID_SIZE_M = 100

def get_weather_data(lat, lon):
    api_key = os.getenv("OPENWEATHER_API_KEY")
    if not api_key:
        return {'wind_speed': 5.0, 'humidity': 0.5, 'temperature': 25.0}
    try:
        url = f"http://api.openweathermap.org/data/2.5/weather?lat={lat}&lon={lon}&appid={api_key}&units=metric"
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            data = response.json()
            return {
                'wind_speed': float(data['wind']['speed']),
                'humidity': float(data['main']['humidity']) / 100.0,
                'temperature': float(data['main']['temp'])
            }
    except Exception:
        pass
    return {'wind_speed': 5.0, 'humidity': 0.5, 'temperature': 25.0}

def main():
    print("=" * 60)
    print("PATCH FEATURE GRID WITH SPATIAL WEATHER")
    print("=" * 60)
    
    input_path = os.path.join(FEATURES_DIR, "uttarakhand_features_100m_v3.tif")
    output_path = os.path.join(OUTPUT_DIR, "uttarakhand_features_100m_v4.tif")
    
    with rasterio.open(input_path) as src:
        features = src.read()
        profile = src.profile
    
    height, width = features.shape[1], features.shape[2]
    print(f"Loaded v3 grid: {width}x{height}")
    
    sample_points = [
        (30.0, 80.0), (30.5, 79.5), (30.5, 80.5),
        (29.8, 78.5), (29.8, 79.5), (29.8, 80.5),
        (30.2, 78.5), (30.2, 79.5), (30.2, 80.5),
    ]
    
    weather_points = []
    for lat, lon in sample_points:
        w = get_weather_data(lat, lon)
        weather_points.append((lat, lon, w))
        print(f"  ({lat:.1f}, {lon:.1f}): wind={w['wind_speed']:.1f}m/s, humidity={w['humidity']:.2f}")
    
    pixel_size_deg = GRID_SIZE_M / 111000.0
    wind_speed_grid = np.zeros((height, width), dtype=np.float32)
    humidity_grid = np.zeros((height, width), dtype=np.float32)
    
    for i in range(height):
        for j in range(width):
            lon = profile['transform'].c + j * pixel_size_deg
            lat = profile['transform'].f + i * (-pixel_size_deg)
            
            distances = []
            weights = []
            for plat, plon, pw in weather_points:
                dist = np.sqrt((lat - plat)**2 + (lon - plon)**2)
                if dist < 1e-6:
                    distances = [dist]
                    weights = [1.0]
                    break
                distances.append(dist)
                weights.append(1.0 / (dist**2))
            
            weights = np.array(weights)
            weights = weights / weights.sum()
            
            wind_speed_grid[i, j] = sum(w * pw['wind_speed'] for w, (_, _, pw) in zip(weights, weather_points))
            humidity_grid[i, j] = sum(w * pw['humidity'] for w, (_, _, pw) in zip(weights, weather_points))
    
    features[7, :, :] = np.clip(wind_speed_grid / 20.0, 0, 1)
    features[8, :, :] = np.clip(humidity_grid, 0, 1)
    
    print(f"\nWind speed range: {wind_speed_grid.min():.1f} to {wind_speed_grid.max():.1f} m/s")
    print(f"Humidity range: {humidity_grid.min():.2f} to {humidity_grid.max():.2f}")
    
    with rasterio.open(output_path, 'w', **profile) as dst:
        dst.write(features)
    
    np_path = os.path.join(OUTPUT_DIR, "uttarakhand_features_100m_v4.npy")
    np.save(np_path, features)
    
    print(f"\nSaved: {output_path}")
    print(f"Saved: {np_path}")
    print("=" * 60)
    print("PATCH COMPLETE")
    print("=" * 60)

if __name__ == "__main__":
    main()
