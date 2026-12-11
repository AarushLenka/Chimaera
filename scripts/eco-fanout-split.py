"""OpenROAD Python: bounded fanout split of exact final ECO, in a NEW directory.

Run with CHIMAERA_ECO_WORK set. This prepares a placement/timing experiment;
it never claims routing, extraction or signoff. No existing logic is moved.
"""
import collections
import hashlib
import json
import math
import os
import re
from pathlib import Path
import odb

ROOT = Path('/home/aarushlenka/GitRepos/Chimaera')
BASE = ROOT / 'runs/cmos5l-residual-sizing-20261019'
WORK = Path(os.environ['CHIMAERA_ECO_WORK']).resolve()
assert WORK.is_relative_to(ROOT / '.local-cmos5l')
assert WORK.is_dir() and not (WORK / 'prepared').exists()
PREP = WORK / 'prepared'
PREP.mkdir()
(WORK / 'executed-eco.py').write_bytes(Path(__file__).read_bytes())


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def rect(box):
    return [box.xMin(), box.yMin(), box.xMax(), box.yMax()]


def physical(inst):
    return inst.getMaster().getName().startswith(('sg13cmos5l_fill_', 'sg13cmos5l_decap_')) and all(t.getSigType() in {'POWER', 'GROUND'} for t in inst.getITerms())


def wire_hash(net):
    wire = net.getWire()
    return digest([(wire.getOpcode(i), wire.getData(i)) for i in range(wire.length())]) if wire else None


db = odb.dbDatabase.create()
source = BASE / 'final/odb/tt_um_chimaera.odb'
assert sha(source) == 'e06c967255735b3d506523d54af13b8f2c4cecfdab98976d0223029c13cd7d7e'
odb.read_db(db, str(source))
block = db.getChip().getBlock()
assert rect(block.getDieArea()) == [0, 0, 1289280, 710640]
rows = json.loads((ROOT / '.local-cmos5l/fanout-connectivity-20261020.json').read_text())['rows']
assert len(rows) == 428
original = {i.getName(): [i.getMaster().getName(), list(i.getOrigin()), i.getOrient(), i.getPlacementStatus(),
    {t.getMTerm().getName(): t.getNet().getName() if t.getNet() else None for t in i.getITerms()}] for i in block.getInsts()}
original_routes = {n.getName(): wire_hash(n) for n in block.getNets()}
slots = collections.defaultdict(list)
occupants = collections.defaultdict(list)
for inst in block.getInsts():
    box = rect(inst.getBBox())
    occupants[box[1]].append((inst.getName(), box, physical(inst)))
    if physical(inst):
        slots[(box[1], box[3])].append([box[0], box[2]])
for key, intervals in list(slots.items()):
    merged = []
    for lo, hi in sorted(intervals):
        if merged and lo <= merged[-1][1]:
            merged[-1][1] = max(hi, merged[-1][1])
        else:
            merged.append([lo, hi])
    slots[key] = merged
row_orients = {r.getBBox().yMin(): r.getOrient() for r in block.getRows()}
default_master = db.findMaster(os.environ.get('CHIMAERA_ECO_BUFFER', 'sg13cmos5l_buf_2'))
master = default_master
width, height, site = master.getWidth(), master.getHeight(), master.getSite().getWidth()
max_distance = int(os.environ.get('CHIMAERA_ECO_MAX_DISTANCE_DBU', '50000'))
assert 0 < max_distance <= 100000
operations, removed, parents, touched = [], {}, {}, set()


def xy(term):
    box = rect(term.getInst().getBBox())
    return [(box[0] + box[2]) // 2, (box[1] + box[3]) // 2]


def allocate(center):
    choices = []
    for (ylo, yhi), intervals in slots.items():
        if yhi - ylo != height:
            continue
        for idx, (lo, hi) in enumerate(intervals):
            if hi - lo < width:
                continue
            x = lo + round((center[0] - width // 2 - lo) / site) * site
            x = max(lo, min(x, hi - width))
            dist = abs(x + width // 2 - center[0]) + abs(ylo + height // 2 - center[1])
            if dist <= max_distance:
                choices.append((dist, ylo, yhi, idx, x))
    if not choices:
        (WORK / 'STOPPED.json').write_text(json.dumps(dict(reason='No legal filler-only slot within bound', max_distance_dbu=max_distance, center=center, completed_buffer_plans=len(operations), buffer=master.getName(), source_odb_sha256=sha(source), source_preserved=True), indent=2) + '\n')
        raise ValueError(f'No physical-only slot within {max_distance/1000} um of {center}; stop without moving logic')
    dist, ylo, yhi, idx, x = min(choices)
    lo, hi = slots[(ylo, yhi)].pop(idx)
    slots[(ylo, yhi)].extend([[a, b] for a, b in ((lo, x), (x + width, hi)) if b > a])
    bbox = [x, ylo, x + width, yhi]
    for name, box, is_physical in occupants[ylo]:
        if name in removed:
            continue
        if box[0] < bbox[2] and box[2] > bbox[0] and box[1] < bbox[3] and box[3] > bbox[1]:
            assert is_physical, name
            removed[name] = original[name]
            odb.dbInst.destroy(block.findInst(name))
    return bbox, dist


mode = os.environ.get('CHIMAERA_ECO_MODE', 'split')
assert mode in {'split', 'clone'}


def partition(sinks):
    if len(sinks) <= 8:
        return [sinks]
    spans = [max(xy(t)[k] for t in sinks) - min(xy(t)[k] for t in sinks) for k in (0, 1)]
    axis = max(range(2), key=lambda k: spans[k])
    ordered = sorted(sinks, key=lambda t: (xy(t)[axis], xy(t)[1-axis], t.getInst().getName(), t.getMTerm().getName()))
    # Bisect into a minimum number of spatial groups with at most eight loads.
    count = math.ceil(len(sinks)/8)
    cut = len(sinks) * (count//2) // count
    return partition(ordered[:cut]) + partition(ordered[cut:])


pending = [dict(r) for r in sorted(rows, key=lambda r: r['pin'])]
processed = 0
while pending:
    record = pending.pop(0)
    net = block.findNet(record['net'])
    assert net and not net.isSpecial()
    sinks = sorted([t for t in net.getITerms() if t.getIoType() == 'INPUT'], key=lambda t: (*xy(t), t.getInst().getName(), t.getMTerm().getName()))
    if len(sinks) <= 8:
        continue
    assert not list(net.getBTerms()), 'Port net needs a separate measured clock-root plan'
    driver = [t for t in net.getITerms() if t.getIoType() == 'OUTPUT']
    assert len(driver) == 1
    clone = mode == 'clone' and net.getSigType() == 'CLOCK'
    if clone:
        source_inst = driver[0].getInst()
        assert source_inst.getMaster().getName().startswith('sg13cmos5l_buf_')
        input_net = source_inst.findITerm('A').getNet()
        assert input_net and input_net.getSigType() == 'CLOCK'
        groups = partition(sinks)
        # Retain the group nearest the original driver's existing placement.
        origin = xy(driver[0])
        retained = min(range(len(groups)), key=lambda i: sum(abs(sum(xy(t)[k] for t in groups[i])//len(groups[i])-origin[k]) for k in (0,1)))
        groups.pop(retained)
    elif mode == 'clone':
        # One signal buffer moves only enough sinks to leave seven + its input.
        input_net = net
        count = len(sinks) - 7
        ordered = sorted(sinks, key=lambda t: (t.getInst().getMaster().getName() != 'sg13cmos5l_antennanp', *xy(t), t.getInst().getName()))
        groups = [ordered[:count]]
        assert len(groups[0]) <= 8
    else:
        input_net = net
        count = math.ceil(len(sinks) / 8)
        groups = [sinks[i * len(sinks) // count:(i + 1) * len(sinks) // count] for i in range(count)]
    for group in groups:
        master = default_master
        internal_master = os.environ.get('CHIMAERA_ECO_INTERNAL_BUFFER')
        if clone and internal_master and all(t.getInst().getMaster().getName().startswith('sg13cmos5l_buf_') for t in group):
            master = db.findMaster(internal_master)
            assert master
        width, height, site = master.getWidth(), master.getHeight(), master.getSite().getWidth()
        center = [sum(xy(t)[k] for t in group) // len(group) for k in (0, 1)]
        bbox, displacement = allocate(center)
        name = f'eco_fanout_20261020_{len(operations)}'
        new_net = odb.dbNet.create(block, name + '_net')
        new_net.setSigType(net.getSigType())
        inst = odb.dbInst.create(block, master, name)
        inst.setOrient(row_orients[bbox[1]])
        inst.setLocation(bbox[0], bbox[1])
        inst.setPlacementStatus('PLACED')
        assert rect(inst.getBBox()) == bbox
        inst.findITerm('A').connect(input_net)
        inst.findITerm('X').connect(new_net)
        for term in inst.getITerms():
            if term.getSigType() in {'POWER', 'GROUND'}:
                term.connect(block.findNet('VPWR' if term.getSigType() == 'POWER' else 'VGND'))
        names = []
        for term in group:
            names.append(term.getInst().getName() + '/' + term.getMTerm().getName())
            term.connect(new_net)
        parents[new_net.getName()] = net.getName()
        touched.add(net.getName())
        touched.add(input_net.getName())
        operations.append(dict(instance=name, master=master.getName(), source_net=net.getName(), input_net=input_net.getName(), cloned_driver=source_inst.getName() if clone else None, output_net=new_net.getName(), signal_type=net.getSigType(), sinks=names, bbox=bbox, requested_center=center, displacement_dbu=displacement))
    assert len([t for t in net.getITerms() if t.getIoType() == 'INPUT']) <= 8
    if clone and len([t for t in input_net.getITerms() if t.getIoType() == 'INPUT']) > 8:
        pending.append(dict(net=input_net.getName(), limit=8))
    processed += 1
    assert len(operations) <= 1200 and processed <= 700, 'Stop at finite topology bound'

hold_evidence = None
hold_parent = os.environ.get('CHIMAERA_ECO_HOLD_PARENT')
if hold_parent:
    parent = Path(hold_parent).resolve()
    assert parent.is_relative_to(ROOT / '.local-cmos5l')
    measured = json.loads((parent / 'SCREEN-RESULT.json').read_text())
    reference_db = odb.dbDatabase.create()
    reference_path = ROOT / '.local-cmos5l/custom-gds-fanout-clone-balanced-screen-20261020/prepared/tt_um_chimaera.odb'
    assert sha(reference_path) == measured['prepared_odb_sha256']
    odb.read_db(reference_db, str(reference_path))
    def topology(b):
        return digest(sorted((i.getName(),i.getMaster().getName(),i.getOrigin(),i.getOrient(),i.getPlacementStatus(),
            sorted((t.getMTerm().getName(),t.getNet().getName() if t.getNet() else None) for t in i.getITerms())) for i in b.getInsts()))
    assert topology(reference_db.getChip().getBlock()) == topology(block), 'Hold measurements belong to a different placed topology'
    report = parent / 'estimated-all-corner-screen/nom_fast_1p32V_m40C/violator_list.rpt'
    targets = re.findall(r'\[hold reg-reg\]\s+\S+\s+->\s+(\S+)\s+:\s+(-?[0-9.]+)', report.read_text())
    assert 0 < len(targets) <= 8
    assert len(targets) == measured['corners']['nom_fast_1p32V_m40C']['timing__hold_vio__count']
    assert all(-0.05 < float(slack) < 0 for _,slack in targets)
    hold_evidence = dict(report=str(report), report_sha256=sha(report), measured_odb_sha256=measured['prepared_odb_sha256'], placed_topology='MATCH', targets=targets)
    master = db.findMaster('sg13cmos5l_dlygate4sd1_1')
    width, height, site = master.getWidth(), master.getHeight(), master.getSite().getWidth()
    for idx,(pin,slack) in enumerate(targets):
        inst_name,pin_name = pin.rsplit('/',1)
        sink = block.findInst(inst_name).findITerm(pin_name)
        assert pin_name == 'D' and sink.getInst().getMaster().getName() == 'sg13cmos5l_dfrbpq_1'
        net = sink.getNet()
        assert net.getSigType() == 'SIGNAL' and len([t for t in net.getITerms() if t.getIoType() == 'INPUT']) == 1
        bbox, displacement = allocate(xy(sink))
        name = f'eco_hold_20261020_{idx}'
        inst = odb.dbInst.create(block, master, name)
        new_net = odb.dbNet.create(block, name + '_net')
        inst.setOrient(row_orients[bbox[1]])
        inst.setLocation(bbox[0], bbox[1])
        inst.setPlacementStatus('PLACED')
        inst.findITerm('A').connect(net)
        inst.findITerm('X').connect(new_net)
        sink.connect(new_net)
        for term in inst.getITerms():
            if term.getSigType() in {'POWER','GROUND'}:
                term.connect(block.findNet('VPWR' if term.getSigType() == 'POWER' else 'VGND'))
        parents[new_net.getName()] = net.getName()
        touched.add(net.getName())
        operations.append(dict(instance=name,master=master.getName(),source_net=net.getName(),input_net=net.getName(),cloned_driver=None,
            output_net=new_net.getName(),signal_type='SIGNAL',sinks=[pin],bbox=bbox,displacement_dbu=displacement,
            reason='Measured estimated fast hold violation',measured_slack_ns=float(slack)))

for name in touched:
    net = block.findNet(name)
    if net.getWire():
        odb.dbWire.destroy(net.getWire())
for name, attrs in original.items():
    if name in removed:
        continue
    inst = block.findInst(name)
    assert [inst.getMaster().getName(), list(inst.getOrigin()), inst.getOrient(), inst.getPlacementStatus()] == attrs[:4], name
    for term in inst.getITerms():
        actual = term.getNet().getName() if term.getNet() else None
        while actual in parents:
            actual = parents[actual]
        assert actual == attrs[4][term.getMTerm().getName()], name
for name, expected in original_routes.items():
    if name not in touched:
        assert wire_hash(block.findNet(name)) == expected, name
def logical_net(name):
    while name in parents:
        name = parents[name]
    return name
for op in operations:
    inst = block.findInst(op['instance'])
    actual = logical_net(inst.findITerm('A').getNet().getName())
    if op['cloned_driver']:
        reference = logical_net(block.findInst(op['cloned_driver']).findITerm('A').getNet().getName())
    else:
        reference = logical_net(op['source_net'])
    assert actual == reference, op['instance']
violators = []
for net in block.getNets():
    if net.isSpecial():
        continue
    sinks = [t for t in net.getITerms() if t.getIoType() == 'INPUT']
    if len(sinks) > 8:
        violators.append([net.getName(), len(sinks)])
assert not violators, violators
odb.write_db(db, str(PREP / 'tt_um_chimaera.odb'))
odb.write_def(block, str(PREP / 'tt_um_chimaera.def'))
manifest = dict(boundary='UNROUTED_FANOUT_EXPERIMENT_NOT_SIGNOFF', mode=mode, hold_evidence=hold_evidence, executed_script_sha256=sha(WORK / 'executed-eco.py'), source_odb_sha256=sha(source), prepared_odb_sha256=sha(PREP / 'tt_um_chimaera.odb'), operations=operations, removed_physical_only=removed,
    original_instances=digest(original), retained_routes=digest({k:v for k,v in original_routes.items() if k not in touched}), touched_nets=sorted(touched), new_net_parents=parents,
    verification='Original functional masters, placement and connectivity modulo noninverting buffers unchanged; all unselected raw wires unchanged; every structural fanout <=8',
    pending=['official placement check', 'all-corner STA', 'routing', 'antenna', 'fresh RCX', 'all physical signoff', 'GDS', 'precheck', 'gate simulation'])
(WORK / 'PLAN.json').write_text(json.dumps(manifest, indent=2) + '\n')
assert sha(source) == manifest['source_odb_sha256']
print(json.dumps(dict(added_cells=len(operations), buffers=sum(o['master'].startswith('sg13cmos5l_buf_') for o in operations), delay_cells=sum(o['master'].startswith('sg13cmos5l_dlygate') for o in operations), removed_physical_cells=len(removed), touched_nets=len(touched), worst_displacement_um=max(o['displacement_dbu'] for o in operations)/1000), indent=2))
