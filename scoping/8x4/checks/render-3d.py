#!/usr/bin/env python3
"""Render the extracted layer stack as a 3D picture with matplotlib."""
import json
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
import numpy as np

source = sys.argv[1] if len(sys.argv) > 1 else "scoping/8x4/runs/gds-3d.json"
target = sys.argv[2] if len(sys.argv) > 2 else "scoping/8x4/runs/gds-3d.png"
data = json.load(open(source))
x0, y0, width, height = data["window"]

figure = plt.figure(figsize=(16, 10), dpi=150)
axes = figure.add_subplot(111, projection="3d")
handles = []

for name, layer in sorted(data["layers"].items(), key=lambda item: item[1]["z1"]):
    z0, z1, colour = layer["z0"], layer["z1"], layer["colour"]
    tops, walls = [], []
    for points in layer["polygons"]:
        polygon = np.array(points)
        tops.append([(px, py, z1) for px, py in polygon])
        for index in range(len(polygon)):
            ax0, ay0 = polygon[index]
            ax1, ay1 = polygon[(index + 1) % len(polygon)]
            walls.append([(ax0, ay0, z0), (ax1, ay1, z0), (ax1, ay1, z1), (ax0, ay0, z1)])
    axes.add_collection3d(Poly3DCollection(tops, facecolor=colour, edgecolor="none", alpha=0.95))
    if walls and z1 - z0 > 0.05:
        darker = tuple(min(1.0, channel * 0.65) for channel in
                       matplotlib.colors.to_rgb(colour))
        axes.add_collection3d(Poly3DCollection(walls, facecolor=darker, edgecolor="none", alpha=0.9))
    handles.append(Patch(facecolor=colour, label=f"{name}  {z0:.2f}-{z1:.2f} um"))

axes.set_xlim(x0, x0 + width)
axes.set_ylim(y0, y0 + height)
axes.set_zlim(0, 8.0)
axes.set_box_aspect((width, height, 8.0 * 0.55))
axes.set_xlabel("x (um)")
axes.set_ylabel("y (um)")
axes.set_zlabel("height (um)")
axes.view_init(elev=24, azim=-62)
axes.legend(handles=handles, loc="upper left", fontsize=8, framealpha=0.9)
axes.set_title(f"Chimaera 8x4, {width:.0f} x {height:.0f} um of the packaged GDS at "
               f"({x0 + width / 2:.0f}, {y0 + height / 2:.0f}) um", fontsize=11)
figure.tight_layout()
figure.savefig(target)
print("RENDER_OK", target)
