"""
FireSight Static Visualization
- Creates a high-quality matplotlib figure
- Shows: risk map, simulation frames, feature stats
- Fast and reliable for demo/presentation
"""

import os
import numpy as np
import rasterio
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
import warnings
warnings.filterwarnings('ignore')

# Paths
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FEATURES_DIR = os.path.join(BASE_DIR, "data", "features")
MODELS_DIR = os.path.join(BASE_DIR, "data", "models")
SIMULATION_DIR = os.path.join(BASE_DIR, "data", "simulation")
OUTPUT_DIR = os.path.join(BASE_DIR, "data", "dashboard")
os.makedirs(OUTPUT_DIR, exist_ok=True)

def create_summary_figure():
    """Create a 2x2 summary figure."""
    print("Creating summary figure...")
    
    # Load risk map
    risk_path = os.path.join(MODELS_DIR, "uttarakhand_fire_risk.tif")
    with rasterio.open(risk_path) as src:
        risk_data = src.read(1)
    
    # Load simulation
    sim_path = os.path.join(SIMULATION_DIR, "fire_spread_simulation.npy")
    simulation = np.load(sim_path)
    
    # Load features
    feat_path = os.path.join(FEATURES_DIR, "uttarakhand_features_100m_v3.tif")
    with rasterio.open(feat_path) as src:
        features = src.read()
    
    # Create figure
    fig, axes = plt.subplots(2, 2, figsize=(16, 12))
    fig.suptitle('FireSight - Uttarakhand Wildfire Risk Analysis', fontsize=16, fontweight='bold')
    
    # Plot 1: Fire Risk Map
    ax1 = axes[0, 0]
    risk_display = np.ma.masked_where(risk_data <= 0, risk_data)
    im1 = ax1.imshow(risk_display, cmap='hot_r', aspect='auto', vmin=0, vmax=1)
    ax1.set_title('Fire Risk Probability (XGBoost)', fontweight='bold')
    ax1.set_xlabel('Grid X (100m cells)')
    ax1.set_ylabel('Grid Y (100m cells)')
    plt.colorbar(im1, ax=ax1, label='Risk Probability')
    
    # Plot 2: 12-hour Simulation
    ax2 = axes[0, 1]
    final_fire = simulation[-1]
    im2 = ax2.imshow(final_fire, cmap='YlOrRd', aspect='auto')
    ax2.set_title('12-Hour Fire Spread Simulation', fontweight='bold')
    ax2.set_xlabel('Grid X (100m cells)')
    ax2.set_ylabel('Grid Y (100m cells)')
    plt.colorbar(im2, ax=ax2, label='Burned Cells')
    
    # Plot 3: Spread over time
    ax3 = axes[1, 0]
    burned_cells = [np.sum(frame) for frame in simulation]
    hours = range(len(burned_cells))
    ax3.plot(hours, burned_cells, 'r-', linewidth=2, marker='o', markersize=4)
    ax3.set_title('Fire Spread Over 12 Hours', fontweight='bold')
    ax3.set_xlabel('Hour')
    ax3.set_ylabel('Burned Cells')
    ax3.grid(True, alpha=0.3)
    ax3.fill_between(hours, burned_cells, alpha=0.3, color='red')
    
    # Plot 4: Feature importance / Elevation
    ax4 = axes[1, 1]
    elevation = features[6, :, :]
    elevation_display = np.ma.masked_where(elevation <= -9999, elevation)
    im4 = ax4.imshow(elevation_display, cmap='terrain', aspect='auto')
    ax4.set_title('Elevation (SRTM DEM)', fontweight='bold')
    ax4.set_xlabel('Grid X (100m cells)')
    ax4.set_ylabel('Grid Y (100m cells)')
    plt.colorbar(im4, ax=ax4, label='Elevation (m)')
    
    plt.tight_layout()
    
    output_path = os.path.join(OUTPUT_DIR, "firesight_summary.png")
    plt.savefig(output_path, dpi=150, bbox_inches='tight', facecolor='white')
    print(f"  Saved: {output_path}")
    plt.close()
    
    return output_path

def create_simulation_animation_frames():
    """Create individual frames for animation."""
    print("\nCreating animation frames...")
    
    sim_path = os.path.join(SIMULATION_DIR, "fire_spread_simulation.npy")
    simulation = np.load(sim_path)
    
    frames_dir = os.path.join(OUTPUT_DIR, "simulation_frames")
    os.makedirs(frames_dir, exist_ok=True)
    
    for t, frame in enumerate(simulation):
        fig, ax = plt.subplots(figsize=(10, 8))
        im = ax.imshow(frame, cmap='YlOrRd', aspect='auto', vmin=0, vmax=1)
        ax.set_title(f'Fire Spread - Hour {t}', fontweight='bold', fontsize=14)
        ax.set_xlabel('Grid X')
        ax.set_ylabel('Grid Y')
        plt.colorbar(im, ax=ax, label='Burned Cells')
        
        frame_path = os.path.join(frames_dir, f"frame_{t:03d}.png")
        plt.savefig(frame_path, dpi=100, bbox_inches='tight', facecolor='white')
        plt.close()
    
    print(f"  Saved {len(simulation)} frames to {frames_dir}")

def main():
    print("=" * 60)
    print("FIRESIGHT VISUALIZATION")
    print("=" * 60)
    
    # Create summary figure
    fig_path = create_summary_figure()
    
    # Create animation frames
    create_simulation_animation_frames()
    
    print("\n" + "=" * 60)
    print("VISUALIZATION COMPLETE")
    print("=" * 60)
    print(f"\nOutput files:")
    print(f"  {OUTPUT_DIR}/firesight_summary.png")
    print(f"  {OUTPUT_DIR}/simulation_frames/ (12 PNG frames)")

if __name__ == "__main__":
    main()
