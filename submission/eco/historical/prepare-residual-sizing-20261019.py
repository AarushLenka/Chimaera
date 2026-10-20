"""Prepare eight measured driver resizes in a new trial; preserve the source."""
import datetime
import hashlib
import json
from pathlib import Path
import shutil
import odb

ROOT = Path('/home/aarushlenka/GitRepos/Chimaera')
BASE = ROOT / 'runs/cmos5l-load-isolation-grt-to-drt-20261018'
TAG = 'cmos5l-residual-sizing-20261019'
RUN = ROOT / 'runs' / TAG
PREP = RUN / 'prepared'
CONFIG = ROOT / '.local-cmos5l' / (TAG + '.json')
SIZES = {
    'fanout4867': 'sg13cmos5l_buf_2',
    'fanout4908': 'sg13cmos5l_buf_2',
    'fanout5005': 'sg13cmos5l_buf_2',
    'fanout513': 'sg13cmos5l_buf_2',
    '_31203_': 'sg13cmos5l_nor2b_2',
    '_42024_': 'sg13cmos5l_nor4_2',
    '_50131_': 'sg13cmos5l_nand2_2',
    '_54147_': 'sg13cmos5l_nand2_2',
}

def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()

def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()

def rect(box):
    return [box.xMin(), box.yMin(), box.xMax(), box.yMax()]

def attrs(inst):
    return [inst.getMaster().getName(), list(inst.getOrigin()), inst.getOrient(),
            inst.getPlacementStatus(),
            sorted((t.getMTerm().getName(), t.getNet().getName() if t.getNet() else None)
                   for t in inst.getITerms())]

def routes(block):
    result = {}
    for n in block.getNets():
        w = n.getWire()
        result[n.getName()] = digest([(w.getOpcode(j), w.getData(j)) for j in range(w.length())]) if w else None
    return result

def guides(block):
    return digest(sorted((n.getName(), sorted((g.getLayer().getName(), rect(g.getBox()),
        g.getViaLayer().getName() if g.getViaLayer() else None) for g in n.getGuides())) for n in block.getNets()))

def special(block):
    boxes = []
    for n in block.getNets():
        for sw in n.getSWires():
            for b in sw.getWires():
                via = (b.getTechVia() or b.getBlockVia()) if b.isVia() else None
                boxes.append((n.getName(), rect(b), b.isVia(),
                    via.getName() if via else b.getTechLayer().getName(),
                    list(b.getViaXY()) if via else None))
    return digest(sorted(boxes))

def physical_only(inst):
    return inst.getMaster().getName().startswith(('sg13cmos5l_decap_', 'sg13cmos5l_fill_')) and all(
        t.getSigType() in {'POWER', 'GROUND'} for t in inst.getITerms())

def overlaps(a, b):
    return a[0] < b[2] and a[2] > b[0] and a[1] < b[3] and a[3] > b[1]

assert not RUN.exists() and not CONFIG.exists(), 'Refusing to overwrite a trial'
archive = json.loads((ROOT / '.local-cmos5l/preserved-20261019-grt-to-drt/VERIFIED.json').read_text())
source = BASE / 'final/odb/tt_um_chimaera.odb'
assert sha(source) == archive['final_odb_sha256']
assert sha(ROOT / 'src/config.json') == '46f5234857a31fdc45f306e8c22bd81f98f0b4cda1003d88e04cf4991428deca'
config = json.loads((BASE / 'resolved.json').read_text())
assert config['DIE_AREA'] == [0, 0, 1289.28, 710.64] and config['CLOCK_PERIOD'] == 20
assert config['GRT_ALLOW_CONGESTION'] is False and config['RT_MAX_LAYER'] == 'Metal4'
for kind in ['SETUP', 'HOLD', 'MAX_SLEW', 'MAX_CAP']:
    assert config[kind + '_VIOLATION_CORNERS'] == ['*']

db = odb.dbDatabase.create()
odb.read_db(db, str(source))
block = db.getChip().getBlock()
assert rect(block.getDieArea()) == [0, 0, 1289280, 710640]
original = {i.getName(): attrs(i) for i in block.getInsts()}
before_routes = routes(block)
before_guides, before_special = guides(block), special(block)
row_orients = {r.getBBox().yMin(): r.getOrient() for r in block.getRows()}
operations, removed, touched = [], {}, set()
for name, master_name in SIZES.items():
    inst = block.findInst(name)
    old = inst.getMaster()
    master = db.findMaster(master_name)
    assert old.getName() == master_name[:-1] + '1' and master
    signature = lambda m: sorted((t.getName(), t.getIoType(), t.getSigType()) for t in m.getMTerms())
    assert signature(old) == signature(master), name
    oldbox = rect(inst.getBBox())
    # Only this target's old footprint and existing physical-only filler sites
    # are available. No neighbouring logic cell is displaced.
    byrow = {}
    for other in block.getInsts():
        if other.getName() == name or physical_only(other):
            b = rect(other.getBBox())
            byrow.setdefault((b[1], b[3]), []).append((b[0], b[2]))
    choices = []
    width, height = master.getWidth(), master.getHeight()
    site = master.getSite().getWidth()
    for (ylo, yhi), intervals in byrow.items():
        if yhi - ylo != height or abs(ylo - oldbox[1]) > 20000:
            continue
        merged = []
        for lo, hi in sorted(intervals):
            if merged and lo <= merged[-1][1]:
                merged[-1][1] = max(hi, merged[-1][1])
            else:
                merged.append([lo, hi])
        for lo, hi in merged:
            if hi - lo < width:
                continue
            target = (oldbox[0] + oldbox[2] - width) // 2
            x = lo + round((target - lo) / site) * site
            x = max(lo, min(x, hi - width))
            distance = abs((2*x + width) - (oldbox[0] + oldbox[2]))/2 + abs(ylo - oldbox[1])
            if distance <= 20000:
                choices.append((distance, ylo, x))
    assert choices, f'No physical-only legal slot within 20 um of {name}'
    distance, y, x = min(choices)
    bbox = [x, y, x + width, y + height]
    for other in list(block.getInsts()):
        if other.getName() != name and overlaps(bbox, rect(other.getBBox())):
            assert physical_only(other), (name, other.getName())
            removed[other.getName()] = attrs(other)
            odb.dbInst.destroy(other)
    for t in inst.getITerms():
        n = t.getNet()
        if n and t.getSigType() == 'SIGNAL':
            assert not n.isSpecial() and n.getSigType() == 'SIGNAL' and not n.getName().startswith('clknet_')
            touched.add(n.getName())
    assert inst.swapMaster(master)
    inst.setOrient(row_orients[y])
    inst.setLocation(x, y)
    assert rect(inst.getBBox()) == bbox
    assert attrs(inst)[4] == original[name][4]
    operations.append({'instance': name, 'from': old.getName(), 'to': master_name,
        'original': original[name], 'prepared': attrs(inst), 'bbox': bbox,
        'center_displacement_um': distance / 1000})

for name in touched:
    n = block.findNet(name)
    assert len(n.getGuides()) > 0, ('No retained guide', name)
    if n.getWire():
        odb.dbWire.destroy(n.getWire())

def verify(b):
    current = {i.getName(): attrs(i) for i in b.getInsts()}
    assert set(current) == set(original) - set(removed)
    for name in current:
        if name not in SIZES:
            assert current[name] == original[name], name
        else:
            assert current[name][4] == original[name][4], name
    assert guides(b) == before_guides and special(b) == before_special
    after = routes(b)
    assert all(after[n] == h for n, h in before_routes.items() if n not in touched)
    assert all(after[n] is None for n in touched)
    for op in operations:
        inst = b.findInst(op['instance'])
        assert attrs(inst) == op['prepared']
        box = rect(inst.getBBox())
        assert not any(overlaps(box, rect(i.getBBox())) for i in b.getInsts() if i.getName() != op['instance'])

verify(block)
PREP.mkdir(parents=True)
odb.write_db(db, str(PREP / 'tt_um_chimaera.odb'))
odb.write_def(block, str(PREP / 'tt_um_chimaera.def'))
reloaded = odb.dbDatabase.create()
odb.read_db(reloaded, str(PREP / 'tt_um_chimaera.odb'))
verify(reloaded.getChip().getBlock())
state0 = json.loads((BASE / '31-misc-reportmanufacturability/state_out.json').read_text())
state = {'metrics': {}}
for kind in ['sdc', 'json_h', 'vh']:
    origin = Path(state0[kind])
    dest = PREP / origin.name
    shutil.copyfile(origin, dest)
    state[kind] = str(dest)
for kind, suffix in [('odb', 'odb'), ('def', 'def'), ('nl', 'nl.v'), ('pnl', 'pnl.v')]:
    state[kind] = str(PREP / ('tt_um_chimaera.' + suffix))
(PREP / 'state_in.json').write_text(json.dumps(state, indent=2) + '\n')
CONFIG.write_text(json.dumps(config, indent=2) + '\n')
manifest = {
    'prepared_at': datetime.datetime.now().astimezone().isoformat(),
    'source_run': str(BASE), 'source_odb_sha256': sha(source),
    'archive_sha256': archive['archive_sha256'],
    'production_config_sha256': sha(ROOT / 'src/config.json'),
    'config_sha256': sha(CONFIG), 'config_policy': 'Exact source resolved JSON; trial-only Metal2 reservation retained',
    'operations': operations, 'removed_physical_only_instances': removed,
    'selected_signal_routes': sorted(touched),
    'retained_route_hash': digest({n:h for n,h in before_routes.items() if n not in touched}),
    'retained_guides_hash': before_guides, 'retained_special_routes_hash': before_special,
    'prepared_odb_sha256': sha(PREP / 'tt_um_chimaera.odb'),
    'verification': 'PASS: ODB round trip; all unselected instance attributes, connectivity, raw wires, guides and power routes unchanged; target bboxes non-overlapping',
    'flow_start': 'OpenROAD.DetailedRouting', 'flow_skip': [],
    'placement_check': 'PENDING official check_placement and netlist export',
    'acceptance': 'PENDING fresh routing, antenna, RCX/all-corner STA/electrical, Magic/KLayout DRC, LVS, GDS and Tiny Tapeout precheck; max-fanout audit and hosted reproducibility remain separate obligations',
}
(RUN / 'TRIAL-MANIFEST.json').write_text(json.dumps(manifest, indent=2) + '\n')
print(json.dumps({'trial': TAG, 'resized': len(operations), 'reroute_nets': len(touched),
    'removed_physical_cells': len(removed), 'maximum_displacement_um': max(o['center_displacement_um'] for o in operations),
    'verification': manifest['verification']}, indent=2), flush=True)
