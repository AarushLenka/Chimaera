"""Read-only analysis of saved routing markers, wires, vias, and guides.

Wire rectangles use the decoded layer/rule width and square end caps. Via
enclosures are exact technology rectangles. This diagnostic never edits ODB.
"""
import collections
import argparse
import json
import re
from pathlib import Path
import odb

ROOT = Path('/home/aarushlenka/GitRepos/Chimaera')
parser = argparse.ArgumentParser()
parser.add_argument('--snapshot', type=Path)
parser.add_argument('--report', type=Path)
parser.add_argument('--output', type=Path)
args = parser.parse_args()
STAGE = ROOT / 'runs/cmos5l-m2-reserve40-20261015/07-openroad-detailedrouting'
db = odb.dbDatabase.create()
odb.read_db(db, str(args.snapshot or STAGE / 'drt_iter45.odb'))
block = db.getChip().getBlock()
units = block.getDbUnitsPerMicron()

def rect(box):
    return [box.xMin(), box.yMin(), box.xMax(), box.yMax()]

def intersects(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]

def decode(net):
    shapes = []
    wire = net.getWire()
    if wire:
        dec = odb.dbWireDecoder()
        dec.begin(wire)
        point = None
        layer = None
        width = None
        while True:
            op = dec.next()
            if op == dec.END_DECODE:
                break
            if op in (dec.PATH, dec.JUNCTION, dec.SHORT, dec.VWIRE):
                layer = dec.getLayer()
                width = layer.getWidth()
                point = None
            elif op == dec.RULE:
                width = dec.getRule().getWidth()
            elif op in (dec.POINT, dec.POINT_EXT):
                current = list(dec.getPoint())
                if point is not None:
                    half = width // 2
                    box = [min(point[0], current[0])-half, min(point[1], current[1])-half,
                           max(point[0], current[0])+half, max(point[1], current[1])+half]
                    shapes.append(dict(kind='wire', layer=layer.getName(), bbox=box,
                                       endpoints=[point, current], width=width))
                point = current
            elif op in (dec.TECH_VIA, dec.VIA):
                via = dec.getTechVia() if op == dec.TECH_VIA else dec.getVia()
                if point is None:
                    raise RuntimeError('Via without decoded point')
                for box in via.getBoxes():
                    via_layer = box.getTechLayer()
                    if via_layer.getRoutingLevel() == 0:
                        continue
                    b = rect(box)
                    shapes.append(dict(kind='via_enclosure', layer=via_layer.getName(),
                                       bbox=[b[0]+point[0], b[1]+point[1], b[2]+point[0], b[3]+point[1]],
                                       via=via.getName(), origin=point.copy()))
                # The next segment lies on the opposite routing layer.
                top, bottom = via.getTopLayer(), via.getBottomLayer()
                layer = bottom if layer == top else top
                width = layer.getWidth()
    for swire in net.getSWires():
        for box in swire.getWires():
            if box.isVia():
                via = box.getTechVia() or box.getBlockVia()
                point = list(box.getViaXY())
                for enclosure in via.getBoxes():
                    via_layer = enclosure.getTechLayer()
                    if via_layer.getRoutingLevel() == 0:
                        continue
                    b = rect(enclosure)
                    shapes.append(dict(kind='power_via_enclosure', layer=via_layer.getName(),
                                       bbox=[b[0]+point[0], b[1]+point[1], b[2]+point[0], b[3]+point[1]],
                                       via=via.getName(), origin=point.copy()))
                continue
            layer = box.getTechLayer()
            if layer:
                shapes.append(dict(kind='special_wire', layer=layer.getName(), bbox=rect(box)))
    return shapes

pattern = re.compile(r'violation type: (.*?)\n\s*srcs: (.*?)\n\s*bbox = \((.*?), (.*?)\) - \((.*?), (.*?)\) on Layer (\S+)')
report = (args.report or STAGE / 'drt-run-0/tt_um_chimaera.drc-45.rpt').read_text()
markers = []
cache = {}
for match in pattern.finditer(report):
    kind, sources, *coords, layer = match.groups()
    box = [round(float(v)*units) for v in coords]
    nearby = [box[0]-500, box[1]-500, box[2]+500, box[3]+500]
    names = re.findall(r'net:(\S+)', sources)
    item = dict(type=kind, layer=layer, bbox_dbu=box, sources=sources, nets=[])
    for name in names:
        net = block.findNet(name)
        if net is None:
            raise RuntimeError('Missing marker net '+name)
        if name not in cache:
            cache[name] = decode(net)
        hits = [s for s in cache[name] if s['layer'] == layer and intersects(s['bbox'], nearby)]
        guides = []
        for guide in net.getGuides():
            guide_box = rect(guide.getBox())
            if intersects(guide_box, nearby):
                guides.append(dict(layer=guide.getLayer().getName(), bbox=guide_box))
        terms = []
        for term in net.getITerms():
            inst = term.getInst()
            terms.append(dict(inst=inst.getName(), pin=term.getMTerm().getName(),
                              master=inst.getMaster().getName(), inst_bbox=rect(inst.getBBox())))
        item['nets'].append(dict(name=name, term_count=net.getITermCount(),
                                 shapes=hits, guides=guides, terminals=terms))
    markers.append(item)

counts = collections.Counter((m['layer'],m['type']) for m in markers)
summary = dict(markers=len(markers), counts={str(k):v for k,v in counts.items()},
               unique_nets=len(cache),
               coordinate_units='database units; 1000 DBU per micrometre',
               limits='Wire segments use layer/rule widths and square endcaps; via enclosures use exact technology boxes. Nearby shapes are within 0.5 um of each marker. No connectivity or signoff claim.')
out = args.output or ROOT / '.local-cmos5l/route-conflicts-20261016.json'
out.write_text(json.dumps(dict(summary=summary, markers=markers), indent=2)+'\n')
print(json.dumps(summary, indent=2))
for marker in markers:
    if marker['type'] != 'Short':
        continue
    shape_kinds = []
    for net in marker['nets']:
        hits = [s for s in net['shapes'] if intersects(s['bbox'], marker['bbox_dbu'])]
        shape_kinds.append((net['name'], sorted({(s['kind'],s.get('via','')) for s in hits})))
    print(marker['layer'], marker['bbox_dbu'], shape_kinds)
print('OUTPUT', out)
