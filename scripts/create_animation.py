"""
FireSight Animation Generator
- Stitches simulation frames into an animated GIF
- Creates a simple HTML viewer with playback controls
"""

import os
import json
import numpy as np
from PIL import Image

SIMULATION_DIR = r"C:\Users\Nirek Jaiswal\Desktop\Prac\data\dashboard\simulation_frames"
OUTPUT_DIR = r"C:\Users\Nirek Jaiswal\Desktop\Prac\data\dashboard"
os.makedirs(OUTPUT_DIR, exist_ok=True)

def create_gif():
    """Create animated GIF from simulation frames."""
    print("Creating fire spread animation...")
    
    frames = []
    for i in range(13):
        frame_path = os.path.join(SIMULATION_DIR, f"frame_{i:03d}.png")
        if os.path.exists(frame_path):
            frames.append(Image.open(frame_path))
    
    if not frames:
        print("  [ERROR] No frames found")
        return
    
    output_path = os.path.join(OUTPUT_DIR, "fire_spread_animation.gif")
    frames[0].save(
        output_path,
        save_all=True,
        append_images=frames[1:],
        duration=500,  # 500ms per frame
        loop=0,
        optimize=True
    )
    
    print(f"  Saved: {output_path}")
    print(f"  Frames: {len(frames)}")
    print(f"  Duration: {len(frames) * 0.5:.1f}s")
    
    return output_path

def create_html_viewer():
    """Create a simple HTML viewer with playback controls."""
    print("\nCreating HTML animation viewer...")
    
    frames = []
    for i in range(13):
        frame_path = f"simulation_frames/frame_{i:03d}.png"
        if os.path.exists(os.path.join(r"C:\Users\Nirek Jaiswal\Desktop\Prac\data\dashboard", frame_path)):
            frames.append(frame_path)
    
    if not frames:
        print("  [ERROR] No frames found")
        return
    
    sim_path = os.path.join(r"C:\Users\Nirek Jaiswal\Desktop\Prac\data\simulation", "fire_spread_simulation.npy")
    burned_cells = [0]
    if os.path.exists(sim_path):
        simulation = np.load(sim_path)
        burned_cells = [int(np.sum(frame)) for frame in simulation]
    
    html = f"""<!DOCTYPE html>
<html>
<head>
    <title>FireSight - Fire Spread Simulation</title>
    <style>
        body {{
            font-family: Arial, sans-serif;
            background: #1a1a1a;
            color: white;
            text-align: center;
            padding: 20px;
        }}
        .container {{
            max-width: 900px;
            margin: 0 auto;
        }}
        h1 {{
            color: #ff6b35;
            margin-bottom: 10px;
        }}
        .frame-container {{
            background: #2a2a2a;
            border: 2px solid #ff6b35;
            border-radius: 10px;
            padding: 20px;
            margin: 20px 0;
        }}
        #frameImage {{
            max-width: 100%;
            height: auto;
            border-radius: 5px;
        }}
        .controls {{
            margin: 20px 0;
        }}
        button {{
            background: #ff6b35;
            color: white;
            border: none;
            padding: 10px 20px;
            margin: 0 5px;
            border-radius: 5px;
            cursor: pointer;
            font-size: 16px;
        }}
        button:hover {{
            background: #e55a2b;
        }}
        button:disabled {{
            background: #666;
            cursor: not-allowed;
        }}
        .info {{
            margin-top: 15px;
            padding: 10px;
            background: #333;
            border-radius: 5px;
            font-size: 14px;
        }}
        .slider {{
            width: 300px;
            margin: 10px 0;
        }}
    </style>
</head>
<body>
    <div class="container">
        <h1>🔥 FireSight - Fire Spread Simulation</h1>
        <p>Uttarakhand Wildfire Risk Prediction System</p>
        
        <div class="frame-container">
            <img id="frameImage" src="{frames[0]}" alt="Fire Spread Frame">
        </div>
        
        <div class="controls">
            <button id="playBtn" onclick="togglePlay()">▶ Play</button>
            <button onclick="resetSim()">⏮ Reset</button>
            <input type="range" class="slider" id="frameSlider" min="0" max="{len(frames)-1}" value="0" onchange="goToFrame(this.value)">
        </div>
        
        <div class="info">
            <p id="frameInfo">Hour 0: Simulation Start</p>
            <p id="burnedInfo">Burned Area: 0.00 km²</p>
        </div>
    </div>
    
    <script>
        let currentFrame = 0;
        let isPlaying = false;
        let playInterval;
        const totalFrames = {len(frames)};
        const frames = {json.dumps(frames)};
        
        const frameInfo = document.getElementById('frameInfo');
        const burnedInfo = document.getElementById('burnedInfo');
        const frameImage = document.getElementById('frameImage');
        const playBtn = document.getElementById('playBtn');
        const frameSlider = document.getElementById('frameSlider');
        
        const burnedCells = {json.dumps(burned_cells)};
        
        function updateFrame(index) {{
            currentFrame = parseInt(index);
            frameImage.src = frames[currentFrame];
            frameSlider.value = currentFrame;
            frameInfo.textContent = `Hour ${{currentFrame}}: ${{currentFrame === 0 ? 'Simulation Start' : currentFrame + ' hour(s) elapsed'}}`;
            
            const burnedKm2 = (burnedCells[currentFrame] * 0.01).toFixed(2);
            burnedInfo.textContent = `Burned Area: ${{burnedKm2}} km² ({{burnedCells[currentFrame]}} cells)`;
        }}
        
        function togglePlay() {{
            if (isPlaying) {{
                clearInterval(playInterval);
                playBtn.textContent = '▶ Play';
                isPlaying = false;
            }} else {{
                playBtn.textContent = '⏸ Pause';
                isPlaying = true;
                playInterval = setInterval(() => {{
                    if (currentFrame >= totalFrames - 1) {{
                        currentFrame = 0;
                    }} else {{
                        currentFrame++;
                    }}
                    updateFrame(currentFrame);
                }}, 1000);
            }}
        }}
        
        function resetSim() {{
            clearInterval(playInterval);
            isPlaying = false;
            playBtn.textContent = '▶ Play';
            updateFrame(0);
        }}
        
        function goToFrame(index) {{
            updateFrame(index);
        }}
        
        // Initialize
        updateFrame(0);
    </script>
</body>
</html>
"""
    
    output_path = os.path.join(OUTPUT_DIR, "fire_spread_animation.html")
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(html)
    
    print(f"  Saved: {output_path}")
    return output_path

def main():
    print("=" * 60)
    print("FIRESIGHT ANIMATION GENERATOR")
    print("=" * 60)
    
    gif_path = create_gif()
    html_path = create_html_viewer()
    
    print("\n" + "=" * 60)
    print("ANIMATION COMPLETE")
    print("=" * 60)
    print(f"\nOutput files:")
    print(f"  {OUTPUT_DIR}/fire_spread_animation.gif")
    print(f"  {OUTPUT_DIR}/fire_spread_animation.html")
    print(f"\nOpen fire_spread_animation.html in a browser for interactive playback.")

if __name__ == "__main__":
    main()
