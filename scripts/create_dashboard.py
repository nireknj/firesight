"""
FireSight Dashboard Generator
- Creates interactive HTML dashboard with folium
- Shows fire risk map, simulation, and feature layers
- Allows click-to-ignite interaction
"""

import os
import numpy as np
import rasterio
from rasterio.transform import from_bounds
import folium
from folium import plugins
import json
import webbrowser
import warnings
warnings.filterwarnings('ignore')

# Paths
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FEATURES_DIR = os.path.join(BASE_DIR, "data", "features")
MODELS_DIR = os.path.join(BASE_DIR, "data", "models")
SIMULATION_DIR = os.path.join(BASE_DIR, "data", "simulation")
OUTPUT_DIR = os.path.join(BASE_DIR, "data", "dashboard")
RAW_DIR = os.path.join(BASE_DIR, "data", "raw")
os.makedirs(OUTPUT_DIR, exist_ok=True)

TARGET_BOUNDS = {
    'west': 77.5,
    'east': 81.0,
    'south': 29.5,
    'north': 31.5
}

def load_raster_as_image(path, colormap='viridis'):
    """Load raster and convert to PNG for web display."""
    import matplotlib.pyplot as plt
    import io
    import base64
    
    with rasterio.open(path) as src:
        data = src.read(1)
        
        # Mask no-data
        if src.nodata is not None:
            data = np.ma.masked_where(data == src.nodata, data)
        
        # Normalize to 0-1
        vmin, vmax = np.percentile(data.compressed() if hasattr(data, 'compressed') else data, [2, 98])
        data = np.clip((data - vmin) / (vmax - vmin + 1e-10), 0, 1)
    
    # Create PNG
    fig, ax = plt.subplots(figsize=(8, 8), dpi=100)
    ax.imshow(data, cmap=colormap, aspect='auto')
    ax.axis('off')
    
    buf = io.BytesIO()
    plt.savefig(buf, format='png', bbox_inches='tight', pad_inches=0)
    plt.close()
    buf.seek(0)
    
    return base64.b64encode(buf.read()).decode()

def load_simulation_frame(frame_index):
    """Load a single simulation frame."""
    sim_path = os.path.join(SIMULATION_DIR, "fire_spread_simulation.npy")
    
    if not os.path.exists(sim_path):
        return None
    
    frames = np.load(sim_path)
    if frame_index < len(frames):
        return frames[frame_index]
    return None

def create_dashboard():
    """Create interactive HTML dashboard."""
    print("=" * 60)
    print("CREATING FIRESIGHT DASHBOARD")
    print("=" * 60)
    
    # Load risk map
    print("\nLoading risk map...")
    risk_path = os.path.join(MODELS_DIR, "uttarakhand_fire_risk.tif")
    
    with rasterio.open(risk_path) as src:
        risk_data = src.read(1)
        risk_profile = src.profile
    
    # Create base map centered on Uttarakhand
    m = folium.Map(
        location=[30.0, 80.0],
        zoom_start=8,
        tiles='OpenStreetMap'
    )
    
    # Add satellite basemap
    folium.TileLayer(
        tiles='https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png',
        attr='OpenStreetMap',
        name='Satellite',
        overlay=False
    ).add_to(m)
    
    # Layer 1: Fire Risk Heatmap
    print("Adding fire risk layer...")
    
    # Downsample risk map for performance
    risk_downsampled = risk_data[::10, ::10]
    risk_bounds = [
        [TARGET_BOUNDS['south'], TARGET_BOUNDS['west']],
        [TARGET_BOUNDS['north'], TARGET_BOUNDS['east']]
    ]
    
    # Create heatmap
    heat_data = []
    for i in range(risk_downsampled.shape[0]):
        for j in range(risk_downsampled.shape[1]):
            risk = float(risk_downsampled[i, j])
            if risk > 0.1:  # Only show moderate-high risk
                lat = float(TARGET_BOUNDS['south'] + (i / risk_downsampled.shape[0]) * (TARGET_BOUNDS['north'] - TARGET_BOUNDS['south']))
                lon = float(TARGET_BOUNDS['west'] + (j / risk_downsampled.shape[1]) * (TARGET_BOUNDS['east'] - TARGET_BOUNDS['west']))
                heat_data.append([lat, lon, risk])
    
    plugins.HeatMap(
        heat_data,
        min_opacity=0.3,
        max_zoom=18,
        radius=15,
        blur=10,
        gradient={0.2: 'blue', 0.4: 'lime', 0.6: 'yellow', 0.8: 'orange', 1.0: 'red'}
    ).add_to(m)
    
    # Layer 2: Historical Fire Points
    print("Adding fire history layer...")
    
    fire_layer = folium.FeatureGroup(name="Historical Fires")
    
    # Sample fire points for visualization
    firms_path = os.path.join(RAW_DIR, "MODIS_FIRMS.csv")
    
    fire_points = []
    with open(firms_path, 'r', encoding='utf-8') as f:
        import csv
        reader = csv.DictReader(f)
        for row in reader:
            try:
                lat = float(row['latitude'])
                lon = float(row['longitude'])
                if (TARGET_BOUNDS['south'] <= lat <= TARGET_BOUNDS['north'] and
                    TARGET_BOUNDS['west'] <= lon <= TARGET_BOUNDS['east']):
                    fire_points.append([lat, lon])
            except:
                continue
    
    # Add sample of fire points (reduced for performance)
    sample_size = min(200, len(fire_points))
    sample_indices = np.random.choice(len(fire_points), sample_size, replace=False)
    
    for idx in sample_indices:
        lat, lon = fire_points[idx]
        folium.CircleMarker(
            location=[float(lat), float(lon)],
            radius=1,
            color='red',
            fill=True,
            fill_opacity=0.3,
            popup=f"Fire: {float(lat):.4f}, {float(lon):.4f}"
        ).add_to(fire_layer)
    
    fire_layer.add_to(m)
    
    # Layer 3: Simulation Controls
    print("Adding simulation controls...")
    
    sim_control = folium.FeatureGroup(name="Simulation")
    
    # Add click handler for ignition
    folium.ClickForMarker(
        popup="Ignition Point"
    ).add_to(sim_control)
    
    # Add JavaScript for simulation trigger
    sim_js = """
    <script>
    function runSimulation(lat, lng) {
        alert('Simulation started at: ' + lat + ', ' + lng);
        // TODO: Call Python backend simulation API
    }
    </script>
    """
    sim_control.add_to(m)
    
    # Add layer control
    folium.LayerControl().add_to(m)
    
    # Add title
    title_html = '''
    <div style="position: fixed; 
                top: 10px; left: 50px; width: 300px; height: 90px; 
                background-color: white; border:2px solid grey; 
                z-index: 9999; font-size: 14px; padding: 10px;
                border-radius: 5px;">
    <h4>FireSight - Uttarakhand Fire Risk</h4>
    <p>Risk Level: High (Red) to Low (Blue)</p>
    <p>Red dots: Historical fire points</p>
    </div>
    '''
    m.get_root().html.add_child(folium.Element(title_html))
    
    # Save dashboard
    output_path = os.path.join(OUTPUT_DIR, "firesight_dashboard.html")
    m.save(output_path)
    
    print(f"\n[OK] Dashboard saved: {output_path}")
    
    # Auto-open in browser
    webbrowser.open(f'file://{output_path}')
    
    return output_path

def create_static_visualization():
    """Create static matplotlib visualization of risk map and simulation."""
    print("\nCreating static visualization...")
    
    import matplotlib.pyplot as plt
    from matplotlib.colors import LinearSegmentedColormap
    
    # Load data
    risk_path = os.path.join(MODELS_DIR, "uttarakhand_fire_risk.tif")
    sim_path = os.path.join(SIMULATION_DIR, "fire_spread_simulation.npy")
    
    with rasterio.open(risk_path) as src:
        risk_data = src.read(1)
    
    simulation = np.load(sim_path)
    
    # Create figure
    fig, axes = plt.subplots(1, 3, figsize=(18, 6))
    
    # Plot 1: Risk map
    ax1 = axes[0]
    risk_display = np.ma.masked_where(risk_data < 0.01, risk_data)
    im1 = ax1.imshow(risk_display, cmap='hot_r', aspect='auto', vmin=0, vmax=1)
    ax1.set_title('Fire Risk Probability', fontsize=14, fontweight='bold')
    ax1.set_xlabel('Longitude')
    ax1.set_ylabel('Latitude')
    plt.colorbar(im1, ax=ax1, label='Risk Probability')
    
    # Plot 2: Simulation final state
    ax2 = axes[1]
    final_state = simulation[-1]
    im2 = ax2.imshow(final_state, cmap='YlOrRd', aspect='auto')
    ax2.set_title('12-Hour Fire Spread Simulation', fontsize=14, fontweight='bold')
    ax2.set_xlabel('Longitude')
    ax2.set_ylabel('Latitude')
    plt.colorbar(im2, ax=ax2, label='Burned Cells')
    
    # Plot 3: Spread over time
    ax3 = axes[2]
    burned_cells = [np.sum(frame) for frame in simulation]
    ax3.plot(range(len(burned_cells)), burned_cells, 'r-', linewidth=2)
    ax3.set_title('Fire Spread Over Time', fontsize=14, fontweight='bold')
    ax3.set_xlabel('Hour')
    ax3.set_ylabel('Burned Cells')
    ax3.grid(True, alpha=0.3)
    
    plt.tight_layout()
    
    output_path = os.path.join(OUTPUT_DIR, "firesight_summary.png")
    plt.savefig(output_path, dpi=150, bbox_inches='tight')
    print(f"  Saved: {output_path}")
    
    plt.show()

def main():
    print("=" * 60)
    print("FIRESIGHT DASHBOARD GENERATOR")
    print("=" * 60)
    
    # Create interactive HTML dashboard
    html_path = create_dashboard()
    
    # Create static visualization
    create_static_visualization()
    
    print("\n" + "=" * 60)
    print("DASHBOARD COMPLETE")
    print("=" * 60)
    print(f"\nOutput files:")
    print(f"  {OUTPUT_DIR}/firesight_dashboard.html")
    print(f"  {OUTPUT_DIR}/firesight_summary.png")
    print(f"\nOpen firesight_dashboard.html in a browser to view.")

if __name__ == "__main__":
    main()
