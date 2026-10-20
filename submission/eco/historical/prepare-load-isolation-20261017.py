"""Prepare only measured-net buffers; preserve all existing functional placements."""
import datetime
import hashlib
import json
from pathlib import Path
import odb

ROOT = Path('/home/aarushlenka/GitRepos/Chimaera')
BASE = ROOT / 'runs/cmos5l-single-wire-20261016'
RUN = ROOT / 'runs/cmos5l-load-isolation-v3-20261017'
ARCHIVE = ROOT / '.local-cmos5l/preserved-20261017-single-wire'
assert (ARCHIVE / 'VERIFIED.json').exists(), 'Baseline must be archived first'
assert not RUN.exists(), 'Use a fresh run directory'
RUN.mkdir()
PREP = RUN / 'prepared'
PREP.mkdir()

def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()

def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()

def route_hash(net):
    wire = net.getWire()
    return digest([(wire.getOpcode(i), wire.getData(i)) for i in range(wire.length())]) if wire else None

db = odb.dbDatabase.create()
source = BASE / 'final/odb/tt_um_chimaera.odb'
odb.read_db(db, str(source))
block = db.getChip().getBlock()
original = {}
for inst in block.getInsts():
    if inst.getMaster().getName() in {'sg13cmos5l_fill_1', 'sg13cmos5l_fill_2'}:
        continue
    original[inst.getName()] = {'master': inst.getMaster().getName(),
        'origin': list(inst.getOrigin()), 'orient': inst.getOrient(), 'status': inst.getPlacementStatus(),
        'pins': {t.getMTerm().getName(): t.getNet().getName() if t.getNet() else None for t in inst.getITerms()}}
(PREP / 'original-instances.json').write_text(json.dumps(original, sort_keys=True) + '\n')
route_hashes = {n.getName(): route_hash(n) for n in block.getNets()}
(PREP / 'original-route-hashes.json').write_text(json.dumps(route_hashes, sort_keys=True) + '\n')
fillers = [i for i in block.getInsts() if i.getMaster().getName() in {'sg13cmos5l_fill_1', 'sg13cmos5l_fill_2'}]
for inst in fillers:
    odb.dbInst.destroy(inst)
# Lock original cells for legalization; their exact statuses are restored afterward.
for inst in block.getInsts():
    inst.setPlacementStatus('LOCKED')

diagnosis = json.loads((ROOT / '.local-cmos5l/extracted-load-diagnosis-20261017.json').read_text())
operations = []
parents = {}
touched = set()

def xy(term):
    b = term.getInst().getBBox()
    return [(b.xMin()+b.xMax())//2, (b.yMin()+b.yMax())//2]

def insert(net, sinks, cell, location, reason):
    assert sinks
    idx = len(operations)
    name = f'eco_load_20261017_{idx}'
    new_name = name + '_net'
    master = db.findMaster(cell)
    assert master and block.findInst(name) is None and block.findNet(new_name) is None
    inst = odb.dbInst.create(block, master, name)
    new = odb.dbNet.create(block, new_name)
    inputs = [t for t in inst.getITerms() if t.getIoType() == 'INPUT' and t.getSigType() == 'SIGNAL']
    outputs = [t for t in inst.getITerms() if t.getIoType() == 'OUTPUT' and t.getSigType() == 'SIGNAL']
    assert len(inputs) == len(outputs) == 1
    inputs[0].connect(net)
    outputs[0].connect(new)
    for t in inst.getITerms():
        if t.getSigType() in {'POWER', 'GROUND'}:
            power = block.findNet('VPWR' if t.getSigType() == 'POWER' else 'VGND')
            assert power and power.isSpecial()
            t.connect(power)
    moved = []
    for term in sinks:
        assert term.getNet().getName() == net.getName() and term.getIoType() == 'INPUT', (name, moved)
        moved.append(term.getInst().getName() + '/' + term.getMTerm().getName())
        term.connect(new)
    inst.setLocation(max(2880, min(location[0], 1280000)), max(3780, min(location[1], 699300)))
    inst.setPlacementStatus('PLACED')
    parents[new_name] = net.getName()
    touched.add(net.getName())
    operations.append({'instance': name, 'master': cell, 'source_net': net.getName(),
        'output_net': new_name, 'sinks': moved, 'requested_xy_dbu': location, 'reason': reason})

def span(group):
    points = [xy(t) for t in group]
    return max(p[0] for p in points)-min(p[0] for p in points)+max(p[1] for p in points)-min(p[1] for p in points)

for record in diagnosis:
    reasons = record['reasons']
    is_cap = any(r['type'] == 'max capacitance' for r in reasons)
    is_slew = any(r['type'] == 'max slew' for r in reasons)
    # NOR3 paths are left alone: isolate only the two unsizeable critical stages.
    critical = record['net'].startswith('loaded_runtime.execution_engine.branch_lookahead_') and record['net'].endswith(('/_099_', '/_400_'))
    if not (is_cap or is_slew or critical):
        continue
    net = block.findNet(record['net'])
    assert net and net.getSigType() == 'SIGNAL' and not net.isSpecial() and not list(net.getBTerms())
    drivers = [t for t in net.getITerms() if t.getIoType() == 'OUTPUT']
    sinks = [t for t in net.getITerms() if t.getIoType() == 'INPUT']
    assert len(drivers) == 1 and sinks
    if is_cap:
        # Deterministic spatial partition. Keep nearby diodes with their nearby gates.
        # Bounding span is a placement heuristic, never a claim of extracted cap.
        groups = []
        for term in sorted(sinks, key=lambda t: (*xy(t), t.getInst().getName(), t.getMTerm().getName())):
            choices = [(span(g+[term]), i) for i, g in enumerate(groups) if len(g)<5 and span(g+[term])<=550000]
            if choices:
                groups[min(choices)[1]].append(term)
            else:
                groups.append([term])
        assert len(groups) >= 2, record['net']
        for group in groups:
            points = [xy(t) for t in group]
            center = [sum(p[k] for p in points)//len(points) for k in [0,1]]
            insert(net, group, 'sg13cmos5l_buf_4', center, 'Measured over-capacitance; spatial sink partition')
    else:
        insert(net, sinks, 'sg13cmos5l_buf_4', xy(drivers[0]),
               'Measured slew violation; isolate weak driver' if is_slew else 'Extracted critical-path load isolation')

hold = block.findInst('_59349_').findITerm('D')
assert hold.getNet().getName() == '_01706_'
assert len(list(hold.getNet().getITerms())) == 2
insert(hold.getNet(), [hold], 'sg13cmos5l_dlygate4sd1_1', xy(hold),
       'Fast extracted hold -0.014599877 ns; dedicated endpoint data net')

# Remove only routes whose sink topology changed. No other raw wire is touched.
for name in touched:
    net = block.findNet(name)
    if net.getWire():
        odb.dbWire.destroy(net.getWire())
for name, expected in route_hashes.items():
    if name not in touched:
        assert route_hash(block.findNet(name)) == expected, name
odb.write_db(db, str(PREP / 'unlegalized.odb'))
config = json.loads((BASE / 'resolved.json').read_text())
assert config['DIE_AREA'] == [0, 0, 1289.28, 710.64] and config['CLOCK_PERIOD'] == 20
assert config['GRT_LAYER_ADJUSTMENTS'] == [0.3, 0.4, 0, 0.3, 0.3]
for kind in ['SETUP', 'HOLD', 'MAX_SLEW', 'MAX_CAP']:
    assert config[kind+'_VIOLATION_CORNERS'] == ['*']
(ROOT / '.local-cmos5l' / (RUN.name+'.json')).write_text(json.dumps(config, indent=2) + '\n')
manifest = {'prepared_at': datetime.datetime.now().astimezone().isoformat(),
    'baseline_odb': str(source), 'baseline_odb_sha256': sha(source),
    'archive_sha256': json.loads((ARCHIVE/'VERIFIED.json').read_text())['archive_sha256'],
    'production_config_sha256': sha(ROOT/'src/config.json'),
    'resolved_config_sha256': sha(BASE/'resolved.json'),
    'operations': operations, 'new_net_parents': parents, 'touched_original_nets': sorted(touched),
    'original_functional_instances': len(original), 'removed_fillers': len(fillers),
    'policy': 'Unchanged original masters, pin connectivity modulo added noninverting buffers, placement, clocks, constraints; only measured nets edited',
    'verification': 'PENDING legalization and connectivity/route invariants',
    'acceptance': 'PENDING fresh official routing/extraction/all-corner timing/electrical/antenna/DRC/LVS/GDS/precheck'}
(RUN/'TRIAL-MANIFEST.json').write_text(json.dumps(manifest, indent=2) + '\n')
print(json.dumps({'trial': str(RUN), 'insertions': len(operations), 'touched_nets': len(touched), 'removed_fillers': len(fillers)}, indent=2))
