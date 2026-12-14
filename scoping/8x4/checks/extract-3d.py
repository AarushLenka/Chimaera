"""Extract a small window of the packaged GDS as a layer stack for a 3D view.

Heights come from the PDK cross-section file
(libs.tech/klayout/tech/xsect/sg13cmos5l_for_EM.xs): activ 0-0.4, cont 0.4-1.04,
metal1 1.04-1.46, via1 1.46-2.00, metal2 2.00-2.49, via2 2.49-3.03,
metal3 3.03-3.52, via3 3.52-4.06, metal4 4.06-4.55, topvia1 4.55-5.40,
topmetal1 5.40-7.40 um. GatPoly is placed at 0.15-0.30 um.
"""
import json
import os

import pya

GDS = "/work/submission/gds/tt_um_chimaera.gds"
OUT = "/work/scoping/8x4/runs/gds-3d.json"

# (layer, datatype): (name, z0, z1, colour)
STACK = {
    (1, 0): ("Activ", 0.00, 0.40, "#2f6f4e"),
    (5, 0): ("GatPoly", 0.15, 0.30, "#b03030"),
    (6, 0): ("Cont", 0.40, 1.04, "#4a4a4a"),
    (8, 0): ("Metal1", 1.04, 1.46, "#2f6fd0"),
    (19, 0): ("Via1", 1.46, 2.00, "#5a5a5a"),
    (10, 0): ("Metal2", 2.00, 2.49, "#c08030"),
    (29, 0): ("Via2", 2.49, 3.03, "#6a6a6a"),
    (30, 0): ("Metal3", 3.03, 3.52, "#30a080"),
    (49, 0): ("Via3", 3.52, 4.06, "#7a7a7a"),
    (50, 0): ("Metal4", 4.06, 4.55, "#a040a0"),
    (125, 0): ("TopVia1", 4.55, 5.40, "#8a8a8a"),
    (126, 0): ("TopMetal1", 5.40, 7.40, "#c8a020"),
}

argument = os.environ.get("WIN", "860,355,24,16")
cx, cy, w, h = (float(value) for value in argument.split(","))

layout = pya.Layout()
layout.read(GDS)
top = layout.top_cell()
dbu = layout.dbu
box = pya.Box(int(round((cx - w / 2) / dbu)), int(round((cy - h / 2) / dbu)),
              int(round((cx + w / 2) / dbu)), int(round((cy + h / 2) / dbu)))

present = {}
for info in layout.layer_infos():
    key = (info.layer, info.datatype)
    if key not in STACK:
        continue
    index = layout.find_layer(info.layer, info.datatype)
    if index is None:
        continue
    region = pya.Region(top.begin_shapes_rec(index)) & pya.Region(box)
    region.merge()
    polygons = []
    for polygon in region.each():
        points = [[round(point.x * dbu, 3), round(point.y * dbu, 3)] for point in polygon.each_point_hull()]
        if len(points) >= 3:
            polygons.append(points)
    if polygons:
        name, z0, z1, colour = STACK[key]
        present[name] = dict(z0=z0, z1=z1, colour=colour, polygons=polygons)
        print(f"LAYER {name} shapes={len(polygons)}")

json.dump(dict(window=[cx - w / 2, cy - h / 2, w, h], layers=present), open(OUT, "w"))
print("EXTRACT_DONE", OUT, "layers", len(present))
