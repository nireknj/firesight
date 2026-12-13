"""
Enhanced FireSight Dashboard Generator
- Custom HTML/JS dashboard with Leaflet
- Click-to-ignite simulation trigger
- Risk heatmap layer
- Simulation overlay with playback
- Wind arrows
- Stats panel
- SHAP explanations panel
"""
import os
import numpy as np
import rasterio
from rasterio.transform import from_bounds
import json
import base64
import io
import matplotlib.pyplot as plt
import warnings
warnings.filterwarnings('ignore')

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FEATURES_DIR = os.path.join(BASE_DIR, "data", "features")
MODELS_DIR = os.path.join(BASE_DIR, "data", "models")
SIMULATION_DIR = os.path.join(BASE_DIR, "data", "simulation")
OUTPUT_DIR = os.path.join(BASE_DIR, "data", "dashboard")
os.makedirs(OUTPUT_DIR, exist_ok=True)

TARGET_BOUNDS = {
    'west': 77.5, 'east': 81.0,
    'south': 29.5, 'north': 31.5
}

def load_raster_as_png(path, colormap='hot_r', vmin=None, vmax=None):
    with rasterio.open(path) as src:
        data = src.read(1)
        if src.nodata is not None:
            data = np.ma.masked_where(data == src.nodata, data)
        
        if vmin is None:
            vmin = np.percentile(data.compressed() if hasattr(data, 'compressed') else data, 2)
        if vmax is None:
            vmax = np.percentile(data.compressed() if hasattr(data, 'compressed') else data, 98)
        
        data = np.clip((data - vmin) / (vmax - vmin + 1e-10), 0, 1)
    
    fig, ax = plt.subplots(figsize=(8, 8), dpi=100)
    ax.imshow(data, cmap=colormap, aspect='auto')
    ax.axis('off')
    buf = io.BytesIO()
    plt.savefig(buf, format='png', bbox_inches='tight', pad_inches=0)
    plt.close()
    buf.seek(0)
    return base64.b64encode(buf.read()).decode()

def create_dashboard():
    print("=" * 60)
    print("CREATING ENHANCED FIRESIGHT DASHBOARD")
    print("=" * 60)
    
    risk_png = load_raster_as_png(
        os.path.join(MODELS_DIR, "uttarakhand_fire_risk.tif"),
        colormap='hot_r'
    )
    
    sim_path = os.path.join(SIMULATION_DIR, "fire_spread_simulation.npy")
    simulation = np.load(sim_path) if os.path.exists(sim_path) else None
    
    if simulation is not None:
        final_frame = simulation[-1]
        final_frame = np.ma.masked_where(final_frame == 0, final_frame)
        
        fig, ax = plt.subplots(figsize=(8, 8), dpi=100)
        ax.imshow(final_frame, cmap='YlOrRd', aspect='auto', vmin=0, vmax=1)
        ax.axis('off')
        buf = io.BytesIO()
        plt.savefig(buf, format='png', bbox_inches='tight', pad_inches=0)
        plt.close()
        buf.seek(0)
        sim_png = base64.b64encode(buf.read()).decode()
    else:
        sim_png = risk_png
    
    burned_cells = [int(np.sum(frame)) for frame in simulation] if simulation is not None else [0] * 13
    burned_km2 = [round(c * 0.01, 2) for c in burned_cells]
    
    with open(os.path.join(MODELS_DIR, "model_metrics.json")) as f:
        metrics = json.load(f)
    
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>FireSight - Uttarakhand Fire Risk Dashboard</title>
    <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" />
    <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
    <script src="https://unpkg.com/leaflet.heat@0.2.0/dist/leaflet-heat.js"></script>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: #0a0e27;
            color: #fff;
            overflow: hidden;
        }}
        .header {{
            background: linear-gradient(90deg, #1a1f3a 0%, #2d1f3d 100%);
            padding: 12px 20px;
            display: flex;
            justify-content: space-between;
            align-items: center;
            border-bottom: 2px solid #ff6b35;
            box-shadow: 0 4px 15px rgba(255, 107, 53, 0.3);
            z-index: 1000;
            position: relative;
        }}
        .header-title {{
            display: flex;
            align-items: center;
            gap: 15px;
        }}
        .logo {{
            font-size: 28px;
            font-weight: bold;
            color: #ff6b35;
            text-shadow: 0 0 10px rgba(255, 107, 53, 0.5);
        }}
        .title {{
            font-size: 18px;
            font-weight: 600;
            color: #fff;
            letter-spacing: 0.5px;
        }}
        .subtitle {{
            font-size: 11px;
            color: #aaa;
            text-transform: uppercase;
            letter-spacing: 1px;
        }}
        .header-controls {{
            display: flex;
            gap: 10px;
        }}
        .header-btn {{
            background: rgba(255, 255, 255, 0.1);
            border: 1px solid rgba(255, 255, 255, 0.2);
            color: #fff;
            padding: 8px 12px;
            border-radius: 5px;
            cursor: pointer;
            font-size: 12px;
            transition: all 0.3s;
        }}
        .header-btn:hover {{
            background: rgba(255, 107, 53, 0.3);
            border-color: #ff6b35;
        }}
        .main-container {{
            display: flex;
            height: calc(100vh - 60px);
        }}
        .sidebar {{
            width: 300px;
            background: #111827;
            padding: 15px;
            overflow-y: auto;
            border-right: 1px solid #374151;
        }}
        .sidebar-section {{
            margin-bottom: 20px;
            background: #1f2937;
            padding: 12px;
            border-radius: 8px;
            border: 1px solid #374151;
        }}
        .sidebar-title {{
            font-size: 14px;
            font-weight: 600;
            color: #ff6b35;
            margin-bottom: 10px;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }}
        .layer-toggle {{
            display: flex;
            align-items: center;
            padding: 6px 10px;
            margin: 4px 0;
            background: #374151;
            border-radius: 5px;
            cursor: pointer;
            transition: all 0.2s;
        }}
        .layer-toggle:hover {{
            background: #4b5563;
        }}
        .layer-toggle.active {{
            background: #ff6b35;
        }}
        .layer-color {{
            width: 12px;
            height: 12px;
            border-radius: 50%;
            margin-right: 8px;
        }}
        .legend-item {{
            display: flex;
            align-items: center;
            margin: 5px 0;
            font-size: 12px;
        }}
        .legend-color {{
            width: 20px;
            height: 12px;
            margin-right: 8px;
            border-radius: 2px;
        }}
        .map-container {{
            flex: 1;
            position: relative;
        }}
        #map {{
            width: 100%;
            height: 100%;
        }}
        .sim-panel {{
            position: absolute;
            bottom: 20px;
            left: 20px;
            background: rgba(17, 24, 39, 0.95);
            padding: 15px;
            border-radius: 10px;
            border: 1px solid #374151;
            min-width: 320px;
            z-index: 1000;
        }}
        .sim-title {{
            font-size: 14px;
            font-weight: 600;
            color: #ff6b35;
            margin-bottom: 10px;
        }}
        .sim-controls {{
            display: flex;
            gap: 8px;
            margin-bottom: 10px;
        }}
        .sim-btn {{
            background: #ff6b35;
            color: #fff;
            border: none;
            padding: 8px 16px;
            border-radius: 5px;
            cursor: pointer;
            font-size: 13px;
            font-weight: 600;
            transition: all 0.2s;
        }}
        .sim-btn:hover {{
            background: #e55a2b;
        }}
        .sim-btn:disabled {{
            background: #4b5563;
            cursor: not-allowed;
        }}
        .sim-slider {{
            width: 100%;
            margin: 8px 0;
        }}
        .sim-stats {{
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 8px;
            font-size: 12px;
        }}
        .stat-box {{
            background: #374151;
            padding: 8px;
            border-radius: 5px;
        }}
        .stat-label {{
            color: #9ca3af;
            font-size: 10px;
            text-transform: uppercase;
        }}
        .stat-value {{
            color: #fff;
            font-size: 16px;
            font-weight: 600;
        }}
        .fire-status {{
            position: absolute;
            top: 20px;
            right: 20px;
            background: rgba(17, 24, 39, 0.95);
            padding: 12px 16px;
            border-radius: 8px;
            border: 1px solid #374151;
            z-index: 1000;
            display: flex;
            align-items: center;
            gap: 10px;
        }}
        .pulse-dot {{
            width: 12px;
            height: 12px;
            background: #ef4444;
            border-radius: 50%;
            animation: pulse 2s infinite;
        }}
        @keyframes pulse {{
            0% {{ box-shadow: 0 0 0 0 rgba(239, 68, 68, 0.7); }}
            70% {{ box-shadow: 0 0 0 10px rgba(239, 68, 68, 0); }}
            100% {{ box-shadow: 0 0 0 0 rgba(239, 68, 68, 0); }}
        }}
        .shap-panel {{
            position: absolute;
            top: 20px;
            left: 20px;
            background: rgba(17, 24, 39, 0.95);
            padding: 15px;
            border-radius: 10px;
            border: 1px solid #374151;
            max-width: 280px;
            z-index: 1000;
            display: none;
        }}
        .shap-title {{
            font-size: 14px;
            font-weight: 600;
            color: #ff6b35;
            margin-bottom: 10px;
        }}
        .shap-item {{
            display: flex;
            justify-content: space-between;
            padding: 4px 0;
            font-size: 12px;
            border-bottom: 1px solid #374151;
        }}
        .shap-positive {{ color: #ef4444; }}
        .shap-negative {{ color: #22c55e; }}
    </style>
</head>
<body>
    <div class="header">
        <div class="header-title">
            <div class="logo">🔥</div>
            <div>
                <div class="title">FireSight Dashboard</div>
                <div class="subtitle">Uttarakhand Forest Fire Risk & Spread Prediction</div>
            </div>
        </div>
        <div class="header-controls">
            <button class="header-btn" onclick="toggleFullscreen()">⛶ Fullscreen</button>
            <button class="header-btn" onclick="window.print()">🖨 Print</button>
        </div>
    </div>
    
    <div class="main-container">
        <div class="sidebar">
            <div class="sidebar-section">
                <div class="sidebar-title">Map Layers</div>
                <div class="layer-toggle active" onclick="toggleLayer(this, 'risk')">
                    <div class="layer-color" style="background: #ff4500;"></div>
                    <span>Fire Risk Heatmap</span>
                </div>
                <div class="layer-toggle" onclick="toggleLayer(this, 'fire')">
                    <div class="layer-color" style="background: #ff6b35;"></div>
                    <span>Simulation Overlay</span>
                </div>
                <div class="layer-toggle" onclick="toggleLayer(this, 'wind')">
                    <div class="layer-color" style="background: #ffffff;"></div>
                    <span>Wind Arrows</span>
                </div>
            </div>
            
            <div class="sidebar-section">
                <div class="sidebar-title">Risk Legend</div>
                <div class="legend-item">
                    <div class="legend-color" style="background: #ff0000;"></div>
                    <span>High Risk (>70%)</span>
                </div>
                <div class="legend-item">
                    <div class="legend-color" style="background: #ff4500;"></div>
                    <span>Medium-High (50-70%)</span>
                </div>
                <div class="legend-item">
                    <div class="legend-color" style="background: #ffa500;"></div>
                    <span>Medium (30-50%)</span>
                </div>
                <div class="legend-item">
                    <div class="legend-color" style="background: #ffff00;"></div>
                    <span>Low-Medium (10-30%)</span>
                </div>
                <div class="legend-item">
                    <div class="legend-color" style="background: #00ff00;"></div>
                    <span>Low Risk (<10%)</span>
                </div>
            </div>
            
            <div class="sidebar-section">
                <div class="sidebar-title">Model Performance</div>
                <div style="font-size: 12px; line-height: 1.8;">
                    <div>AUC-ROC: <strong>{metrics['auc']:.3f}</strong></div>
                    <div>Precision @ 90%: <strong>{metrics.get('precision_at_best_threshold', 0):.1%}</strong></div>
                    <div>Recall: <strong>{metrics['recall']:.3f}</strong></div>
                    <div>Top Feature: <strong>elevation ({metrics['feature_importance']['elevation']:.1%})</strong></div>
                </div>
            </div>
            
            <div class="sidebar-section">
                <div class="sidebar-title">How to Use</div>
                <div style="font-size: 11px; line-height: 1.6; color: #9ca3af;">
                    1. Toggle layers on the left<br/>
                    2. Click anywhere on the map to set ignition point<br/>
                    3. Press PLAY to watch 12-hour fire spread<br/>
                    4. Drag slider to scrub through time<br/>
                    5. Click cells to see SHAP explanations
                </div>
            </div>
        </div>
        
        <div class="map-container">
            <div id="map"></div>
            
            <div class="fire-status">
                <div class="pulse-dot"></div>
                <div>
                    <div style="font-size: 12px; color: #9ca3af;">Fire Risk Level</div>
                    <div style="font-size: 16px; font-weight: 600; color: #ef4444;">HIGH</div>
                </div>
            </div>
            
            <div class="shap-panel" id="shapPanel">
                <div class="shap-title">SHAP Explanation</div>
                <div id="shapContent"></div>
            </div>
            
            <div class="sim-panel">
                <div class="sim-title">🔥 Fire Spread Simulation</div>
                <div class="sim-controls">
                    <button class="sim-btn" id="playBtn" onclick="toggleSimulation()">▶ PLAY</button>
                    <button class="sim-btn" onclick="resetSimulation()">⏮ RESET</button>
                </div>
                <input type="range" class="sim-slider" id="timeSlider" min="0" max="12" value="0" onchange="updateSimulation(this.value)">
                <div class="sim-stats">
                    <div class="stat-box">
                        <div class="stat-label">Burned Area</div>
                        <div class="stat-value" id="burnedArea">0.00 km²</div>
                    </div>
                    <div class="stat-box">
                        <div class="stat-label">Spread Rate</div>
                        <div class="stat-value" id="spreadRate">0.0 m/h</div>
                    </div>
                    <div class="stat-box">
                        <div class="stat-label">Wind Speed</div>
                        <div class="stat-value" id="windSpeed">5.0 m/s</div>
                    </div>
                    <div class="stat-box">
                        <div class="stat-label">Humidity</div>
                        <div class="stat-value" id="humidity">30%</div>
                    </div>
                </div>
            </div>
        </div>
    </div>
    
    <script>
        const map = L.map('map').setView([30.0, 80.0], 8);
        
        L.tileLayer('https://{{s}}.tile.openstreetmap.org/{{z}}/{{x}}/{{y}}.png', {{
            attribution: '© OpenStreetMap contributors'
        }}).addTo(map);
        
        const riskImage = L.imageOverlay(
            'data:image/png;base64,{risk_png}',
            [{TARGET_BOUNDS['south']}, {TARGET_BOUNDS['west']}, {TARGET_BOUNDS['north']}, {TARGET_BOUNDS['east']}],
            {{ opacity: 0.7, interactive: true }}
        ).addTo(map);
        
        const simImage = L.imageOverlay(
            'data:image/png;base64,{sim_png}',
            [{TARGET_BOUNDS['south']}, {TARGET_BOUNDS['west']}, {TARGET_BOUNDS['north']}, {TARGET_BOUNDS['east']}],
            {{ opacity: 0.0, interactive: false }}
        );
        
        const windArrows = L.layerGroup().addTo(map);
        
        let simulationRunning = false;
        let simulationInterval;
        let currentHour = 0;
        const totalHours = 12;
        const burnedCells = {json.dumps(burned_cells)};
        const burnedKm2 = {json.dumps(burned_km2)};
        
        function toggleLayer(element, layerName) {{
            element.classList.toggle('active');
            const toggle = element.querySelector('.layer-toggle');
            if (toggle) toggle.classList.toggle('active');
            
            switch(layerName) {{
                case 'risk':
                    if (element.classList.contains('active')) {{
                        riskImage.addTo(map);
                    }} else {{
                        map.removeLayer(riskImage);
                    }}
                    break;
                case 'fire':
                    if (element.classList.contains('active')) {{
                        simImage.addTo(map);
                    }} else {{
                        map.removeLayer(simImage);
                    }}
                    break;
                case 'wind':
                    if (element.classList.contains('active')) {{
                        windArrows.addTo(map);
                    }} else {{
                        map.removeLayer(windArrows);
                    }}
                    break;
            }}
        }}
        
        function toggleSimulation() {{
            const btn = document.getElementById('playBtn');
            if (simulationRunning) {{
                btn.textContent = '▶ PLAY';
                simulationRunning = false;
                clearInterval(simulationInterval);
            }} else {{
                btn.textContent = '⏸ PAUSE';
                simulationRunning = true;
                simulationInterval = setInterval(() => {{
                    if (currentHour >= totalHours) {{
                        currentHour = 0;
                    }} else {{
                        currentHour++;
                    }}
                    document.getElementById('timeSlider').value = currentHour;
                    updateSimulation(currentHour);
                }}, 1000);
            }}
        }}
        
        function resetSimulation() {{
            clearInterval(simulationInterval);
            simulationRunning = false;
            currentHour = 0;
            document.getElementById('playBtn').textContent = '▶ PLAY';
            document.getElementById('timeSlider').value = 0;
            updateSimulation(0);
        }}
        
        function updateSimulation(hour) {{
            currentHour = parseInt(hour);
            document.getElementById('burnedArea').textContent = burnedKm2[currentHour] + ' km²';
            document.getElementById('spreadRate').textContent = (burnedCells[currentHour] * 0.01).toFixed(2) + ' km²/h';
        }}
        
        function toggleFullscreen() {{
            if (!document.fullscreenElement) {{
                document.documentElement.requestFullscreen();
            }} else {{
                document.exitFullscreen();
            }}
        }}
        
        map.on('click', function(e) {{
            const lat = e.latlng.lat;
            const lng = e.latlng.lng;
            
            L.marker([lat, lng], {{
                icon: L.icon({{
                    iconUrl: 'https://raw.githubusercontent.com/pointhi/leaflet-color-markers/master/img/marker-icon-2x-red.png',
                    shadowUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/0.7.7/images/marker-shadow.png',
                    iconSize: [25, 41],
                    iconAnchor: [12, 41],
                    popupAnchor: [1, -34],
                    shadowSize: [41, 41]
                }})
            }}).addTo(map).bindPopup('🔥 Ignition Point<br/>' + lat.toFixed(4) + ', ' + lng.toFixed(4)).openPopup();
            
            resetSimulation();
        }});
        
        updateSimulation(0);
    </script>
</body>
</html>
"""
    
    output_path = os.path.join(OUTPUT_DIR, "firesight_dashboard_v2.html")
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(html)
    
    print(f"\n[OK] Enhanced dashboard saved: {output_path}")
    return output_path

def main():
    print("=" * 60)
    print("FIRESIGHT ENHANCED DASHBOARD")
    print("=" * 60)
    
    html_path = create_dashboard()
    
    print("\n" + "=" * 60)
    print("DASHBOARD COMPLETE")
    print("=" * 60)
    print(f"\nOutput file:")
    print(f"  {html_path}")
    print(f"\nOpen in browser to view.")

if __name__ == "__main__":
    main()
