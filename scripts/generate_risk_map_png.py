import rasterio
import numpy as np
from matplotlib import pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RISK_TIF = os.path.join(BASE_DIR, "data", "models", "uttarakhand_fire_risk.tif")
OUT_PNG = os.path.join(BASE_DIR, "data", "models", "uttarakhand_fire_risk.png")

with rasterio.open(RISK_TIF) as src:
    risk = src.read(1)
    profile = src.profile

mask = risk < 0
risk = np.clip(risk, 0, 1)

colors = [
    (0.0, (0.133, 0.545, 0.133)),
    (0.25, (0.180, 0.702, 0.180)),
    (0.5, (1.0, 1.0, 0.0)),
    (0.75, (1.0, 0.5, 0.0)),
    (1.0, (0.8, 0.0, 0.0))
]
cmap = LinearSegmentedColormap.from_list("firesight", colors, N=256)

fig, ax = plt.subplots(figsize=(19.425, 11.1), dpi=200)
ax.imshow(risk, cmap=cmap, vmin=0, vmax=1, interpolation="nearest")
ax.axis("off")
fig.patch.set_facecolor("none")
ax.set_facecolor("none")
plt.tight_layout(pad=0)
plt.savefig(OUT_PNG, transparent=True, dpi=200, bbox_inches="tight", pad_inches=0)
plt.close()
print(f"Saved: {OUT_PNG}")
print(f"Shape: {risk.shape}")
