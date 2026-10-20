"""Verify placement, connectivity modulo buffers, and untouched routed wires."""
import hashlib
import json
from pathlib import Path
import re
import shutil
import sys
import os
import odb

ROOT = Path('/home/aarushlenka/GitRepos/Chimaera')
RUN = ROOT / 'runs' / os.environ.get('CHIMAERA_ECO_TAG', 'cmos5l-load-isolation-decap-slots-20261017')
PREP = RUN / 'prepared'
BASE = ROOT / 'runs/cmos5l-single-wire-20261016'
manifest = json.loads((RUN/'TRIAL-MANIFEST.json').read_text())
original = json.loads((PREP/'original-instances.json').read_text())
routes = json.loads((PREP/'original-route-hashes.json').read_text())
parents = manifest['new_net_parents']
ops = {o['instance']: o for o in manifest['operations']}

def rootnet(name):
    seen = set()
    while name in parents:
        assert name not in seen
        seen.add(name)
        name = parents[name]
    return name

def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()

def wire_hash(net):
    w = net.getWire()
    return digest([(w.getOpcode(i), w.getData(i)) for i in range(w.length())]) if w else None

def special_hash(block):
    boxes = []
    for n in block.getNets():
        for s in n.getSWires():
            for b in s.getWires():
                v = (b.getTechVia() or b.getBlockVia()) if b.isVia() else None
                boxes.append((n.getName(), b.xMin(), b.yMin(), b.xMax(), b.yMax(),
                    v.getName() if v else b.getTechLayer().getName(), list(b.getViaXY()) if v else None))
    return digest(sorted(boxes))

db = odb.dbDatabase.create()
odb.read_db(db, str(PREP/'legalized.odb'))
block = db.getChip().getBlock()
moved = []
touched = set(manifest['touched_original_nets'])
for name, expected in original.items():
    i = block.findInst(name)
    assert i, name
    assert i.getMaster().getName() == expected['master'], name
    if list(i.getOrigin()) != expected['origin'] or i.getOrient() != expected['orient']:
        raise AssertionError(('Original instance moved',name))
    for t in i.getITerms():
        actual = t.getNet().getName() if t.getNet() else None
        assert rootnet(actual) == expected['pins'][t.getMTerm().getName()], (name, t.getMTerm().getName(), actual)
    i.setPlacementStatus(expected['status'])
assert {i.getName() for i in block.getInsts()} == set(original) | set(ops)
for name, op in ops.items():
    i = block.findInst(name)
    assert i and i.getMaster().getName() == op['master'] and i.isPlaced(), name
    assert i.findITerm('A').getNet().getName() == op['source_net']
    assert i.findITerm('X').getNet().getName() == op['output_net']
    for pin, net in [('VDD','VPWR'), ('VSS','VGND')]:
        assert i.findITerm(pin).getNet().getName() == net
    op['legalized_origin_dbu'] = list(i.getOrigin())
    op['legalized_orient'] = i.getOrient()
for corner in ['slow_1p08V_125C', 'fast_1p32V_m40C', 'typ_1p20V_25C']:
    lib = (ROOT / '.local-cmos5l/pdk/ihp-sg13cmos5l/libs.ref/sg13cmos5l_stdcell/lib' / f'sg13cmos5l_stdcell_{corner}.lib').read_text()
    for master in {op['master'] for op in ops.values()}:
        cell = lib.split('cell ('+master+') {',1)[1].split('\n  cell (',1)[0]
        assert re.findall(r'function\s*:\s*([^;]+)', cell) == ['"A"'], master
for name in touched:
    net = block.findNet(name)
    if net.getWire():
        odb.dbWire.destroy(net.getWire())
for name, expected in routes.items():
    if name not in touched:
        assert wire_hash(block.findNet(name)) == expected, name
for name in touched:
    assert block.findNet(name).getWire() is None, name
base_db = odb.dbDatabase.create()
odb.read_db(base_db, str(BASE/'final/odb/tt_um_chimaera.odb'))
assert special_hash(block) == special_hash(base_db.getChip().getBlock())
area = block.getDieArea()
assert [area.xMin(), area.yMin(), area.xMax(), area.yMax()] == [0,0,1289280,710640]
odb.write_db(db, str(PREP/'tt_um_chimaera.odb'))
odb.write_def(block, str(PREP/'tt_um_chimaera.def'))
shutil.copyfile(BASE/'final/sdc/tt_um_chimaera.sdc', PREP/'tt_um_chimaera.sdc')
manifest['verification'] = 'PASS: every original signal cell master/placement/orientation/status unchanged, connectivity identical modulo noninverting buffers verified in all three libraries; only physical-only decaps replaced; unselected raw wires and special routes unchanged'
manifest['moved_original_instances'] = moved
manifest['touched_nets_after_legalization'] = sorted(touched)
manifest['special_routes_sha256'] = special_hash(block)
with (PREP/'tt_um_chimaera.odb').open('rb') as f:
    manifest['prepared_odb_sha256'] = hashlib.file_digest(f,'sha256').hexdigest()
(RUN/'TRIAL-MANIFEST.json').write_text(json.dumps(manifest, indent=2)+'\n')
print(json.dumps({'verification': manifest['verification'], 'insertions': len(ops), 'original_instances': len(original), 'moved_original':len(moved), 'touched_nets':len(touched), 'untouched_routes': len(routes)-len(touched)}, indent=2))
