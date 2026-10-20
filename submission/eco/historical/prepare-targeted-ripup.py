"""Prepare a separately auditable selective rip-up; never overwrite evidence."""
import datetime
import argparse
import hashlib
import json
from pathlib import Path
import re
import odb

ROOT = Path('/home/aarushlenka/GitRepos/Chimaera')
parser = argparse.ArgumentParser()
mode = parser.add_mutually_exclusive_group()
mode.add_argument('--post-antenna-cover', action='store_true')
mode.add_argument('--single-wire', action='store_true')
args = parser.parse_args()
TAG = 'cmos5l-postantenna-cover-20261016' if args.post_antenna_cover else 'cmos5l-targeted-ripup-20261016'
RUN = ROOT / 'runs' / TAG
BASE = ROOT / ('runs/cmos5l-targeted-ripup-20261016' if args.post_antenna_cover else 'runs/cmos5l-m2-reserve40-20261015')
STAGE = BASE / ('01-openroad-detailedrouting' if args.post_antenna_cover else '07-openroad-detailedrouting')
SNAPSHOT = STAGE / ('drt_iter42.odb' if args.post_antenna_cover else 'drt_iter45.odb')
REPORT = STAGE / ('drt-run-1/tt_um_chimaera.drc-42.rpt' if args.post_antenna_cover else 'drt-run-0/tt_um_chimaera.drc-45.rpt')
FRESH = ROOT / ('.local-cmos5l/targeted42-fresh.drc' if args.post_antenna_cover else '.local-cmos5l/snapshot45-fresh.drc')
if args.single_wire:
    TAG = 'cmos5l-single-wire-20261016'
    RUN = ROOT / 'runs' / TAG
    BASE = ROOT / 'runs/cmos5l-postantenna-cover-20261016'
    STAGE = BASE / '01-openroad-detailedrouting'
    SNAPSHOT = STAGE / 'drt_iter52.odb'
    REPORT = STAGE / 'drt-run-0/tt_um_chimaera.drc-52.rpt'
    FRESH = ROOT / '.local-cmos5l/postantenna52-fresh.drc'
CONFIG = ROOT / '.local-cmos5l' / (TAG+'.json')

def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()

def digest(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(',', ':')).encode()).hexdigest()

def rect(box):
    return [box.xMin(), box.yMin(), box.xMax(), box.yMax()]

def topology(block):
    result = []
    for net in block.getNets():
        result.append((net.getName(), net.getSigType(),
                       sorted((t.getInst().getName(), t.getMTerm().getName()) for t in net.getITerms()),
                       sorted(t.getName() for t in net.getBTerms())))
    return digest(sorted(result))

def placement(block):
    return digest(sorted((i.getName(), i.getMaster().getName(), i.getOrigin(), i.getOrient(),
                          i.getPlacementStatus()) for i in block.getInsts()))

def routes(block):
    result = {}
    for net in block.getNets():
        wire = net.getWire()
        result[net.getName()] = (digest([(wire.getOpcode(i), wire.getData(i)) for i in range(wire.length())])
                                 if wire else None)
    return result

def guides(block):
    return digest(sorted((n.getName(), sorted((g.getLayer().getName(), rect(g.getBox()),
                                               g.getViaLayer().getName() if g.getViaLayer() else None)
                                              for g in n.getGuides())) for n in block.getNets()))

def special_routes(block):
    boxes = []
    for net in block.getNets():
        for swire in net.getSWires():
            for b in swire.getWires():
                via = b.getTechVia() or b.getBlockVia() if b.isVia() else None
                boxes.append((net.getName(), rect(b), b.isVia(),
                              via.getName() if via else b.getTechLayer().getName(),
                              list(b.getViaXY()) if via else None))
    return digest(sorted(boxes))

expected_snapshot = ('899a4d57a4e22fc53cee7ccd1b33187a3dc4e5c9fc9106e0b3818eff14bd8425' if args.post_antenna_cover else 'cacfcb9e1aa53934041fbf201d7a5b7222d56d7be3c74ef92b3578fcfc86e5dd')
expected_report = ('b8c899fa9d14fbcec306f05e0b7fce18a8aa3dc9c9e200deedff35d91de52af2' if args.post_antenna_cover else '61b4c5bafd8e54ea0dea28fa40d5fef96c2a987ecc1a5374e5d41adc63e061dd')
if args.single_wire:
    expected_snapshot = '70e8351bc2e19d132767069aab39b6d05a86385f5195ee27fc52dfd921416931'
    expected_report = 'cff0ffa5463ba792ee3887e487046d0d04403e4dd5d63f39541d080cf360245b'
assert sha(SNAPSHOT) == expected_snapshot
assert sha(REPORT) == expected_report
assert not RUN.exists(), 'Refusing to reuse run directory'
assert not CONFIG.exists(), 'Refusing to replace trial config'
config = json.loads((BASE/'resolved.json').read_text())
assert config['DIE_AREA'] == [0,0,1289.28,710.64]
assert config['CLOCK_PERIOD'] == 20
assert config['RT_MIN_LAYER'] == 'Metal2' and config['RT_MAX_LAYER'] == 'Metal4'
assert config['DRT_OPT_ITERS'] == 64
assert config['GRT_ALLOW_CONGESTION'] is False
assert config['GRT_LAYER_ADJUSTMENTS'] == [0.3,0.4,0,0.3,0.3]
for kind in ['SETUP','HOLD','MAX_SLEW','MAX_CAP']:
    assert config[kind+'_VIOLATION_CORNERS'] == ['*']
corners = {'nom_slow_1p08V_125C','nom_fast_1p32V_m40C','nom_typ_1p20V_25C'}
assert set(config['PNR_CORNERS']) == corners == set(config['STA_CORNERS'])
for key in ['RUN_MAGIC_DRC','RUN_KLAYOUT_DRC','RUN_LVS','RUN_MCSTA','RUN_SPEF_EXTRACTION',
            'ERROR_ON_TR_DRC','ERROR_ON_MAGIC_DRC','ERROR_ON_KLAYOUT_DRC','ERROR_ON_LVS_ERROR']:
    assert config[key], key
db = odb.dbDatabase.create()
odb.read_db(db,str(SNAPSHOT))
block = db.getChip().getBlock()
assert rect(block.getDieArea()) == [0,0,1289280,710640]
marker_nets = set(re.findall(r'net:(\S+)', REPORT.read_text()))
fresh_report = FRESH.read_text()
fresh_nets = set(re.findall(r'net:(\S+)', fresh_report))
marker_nets |= fresh_nets
selected = []
protected = []
for name in sorted(marker_nets):
    net = block.findNet(name)
    assert net is not None, name
    if net.isSpecial() or net.getSigType() in ['POWER','GROUND','CLOCK'] or name.startswith('clknet_'):
        protected.append(name)
    else:
        assert net.getWire() is not None, name
        selected.append(name)
assert selected and len(selected) < 100
constraints = []
for source_line in re.findall(r'srcs: (.*)', REPORT.read_text()+'\n'+fresh_report):
    candidates = set(re.findall(r'net:(\S+)',source_line)) & set(selected)
    assert candidates, source_line
    constraints.append(frozenset(candidates))
antenna_diodes = sorted(i.getName() for i in block.getInsts() if i.getMaster().getName() == 'sg13cmos5l_antennanp')
if args.single_wire:
    previous = json.loads((BASE/'TRIAL-MANIFEST.json').read_text())
    assert previous['retained_antenna_diode_instances'] == antenna_diodes
    assert '_10149_' in previous['selected_nets'] and '_10146_' not in previous['selected_nets']
    assert marker_nets == {'_10146_', '_10149_'}
    assert len(re.findall(r'violation type:', REPORT.read_text())) == 1
    assert REPORT.read_text() == fresh_report
    selected = ['_10146_']
    assert all(c & set(selected) for c in constraints)
    assert block.findNet('_10146_').getITermCount() == 2
    print('SINGLE_WIRE_REPAIR', selected, flush=True)
if args.post_antenna_cover:
    # Exact minimum-cardinality hitting set: each marker must lose at least
    # one eligible signal route. Clock and power nets are never candidates.
    constraints = sorted(set(constraints), key=lambda c: (len(c), sorted(c)))
    costs = {n: block.findNet(n).getWire().length() for n in selected}
    best = set(selected)
    def objective(chosen):
        return (len(chosen), sum(costs[n] for n in chosen), tuple(sorted(chosen)))
    def search(chosen):
        global best
        remaining = [c for c in constraints if not c & chosen]
        if not remaining:
            if objective(chosen) < objective(best):
                best = set(chosen)
            return
        if len(chosen) >= len(best):
            return
        for name in sorted(remaining[0], key=lambda n: (costs[n], n)):
            search(chosen | {name})
    search(set())
    selected = sorted(best)
    assert all(c & best for c in constraints)
    print('MINIMUM_COVER', objective(best), flush=True)
    # Confirm that the saved post-antenna state contains exactly the original
    # instances plus the 84 diode insertions logged by the official flow.
    original_db = odb.dbDatabase.create()
    odb.read_db(original_db, str(BASE/'prepared/tt_um_chimaera.odb'))
    original = original_db.getChip().getBlock()
    original_instances = {i.getName(): i.getMaster().getName() for i in original.getInsts()}
    current_instances = {i.getName(): i.getMaster().getName() for i in block.getInsts()}
    assert all(current_instances.get(n) == m for n,m in original_instances.items())
    inserted = set(current_instances) - set(original_instances)
    assert len(inserted) == 84 and all(current_instances[n] == 'sg13cmos5l_antennanp' for n in inserted)
    print('PRESERVED_84_INSERTED_DIODES', flush=True)
print('SELECTED',len(selected),'PROTECTED',protected,flush=True)
invariants = dict(topology=topology(block), placement=placement(block),
                  guides=guides(block), special_routes=special_routes(block))
before = routes(block)
for name in selected:
    odb.dbWire.destroy(block.findNet(name).getWire())
after = routes(block)
assert {name for name in before if before[name] != after[name]} == set(selected)
assert all(after[name] is None for name in selected)
assert invariants == dict(topology=topology(block), placement=placement(block),
                          guides=guides(block), special_routes=special_routes(block))
prepared = RUN/'prepared'
prepared.mkdir(parents=True)
odb_path = prepared/'tt_um_chimaera.odb'
def_path = prepared/'tt_um_chimaera.def'
odb.write_db(db,str(odb_path))
odb.write_def(block,str(def_path))
check_db = odb.dbDatabase.create()
odb.read_db(check_db,str(odb_path))
check = check_db.getChip().getBlock()
assert invariants == dict(topology=topology(check), placement=placement(check),
                          guides=guides(check), special_routes=special_routes(check))
assert routes(check) == after
state = json.loads((STAGE/'state_in.json').read_text())
state['odb'] = str(odb_path)
state['def'] = str(def_path)
state_path = prepared/'state_in.json'
state_path.write_text(json.dumps(state,indent=2)+'\n')
CONFIG.write_text(json.dumps(config,indent=2)+'\n')
manifest = dict(prepared_at=datetime.datetime.now().astimezone().isoformat(),
                source_snapshot=str(SNAPSHOT), source_snapshot_sha256=sha(SNAPSHOT),
                source_report_sha256=sha(REPORT), prepared_odb_sha256=sha(odb_path),
                config_sha256=sha(CONFIG), selected_nets=selected, protected_marker_nets=protected,
                fresh_report_sha256=sha(FRESH),
                selection=('Only _10146_: reroute the crossing wire-side net while retaining _10149_ via-side route as input.' if args.single_wire else 'Exact minimum-cardinality signal-net cover of saved and fresh marker union; ties minimize removed dbWire opcode count.' if args.post_antenna_cover else 'All signal nets in the union of iteration-45 and fresh-check markers; power, ground and clock routes retained.'),
                retained_antenna_diode_instances=antenna_diodes,
                invariant_hashes=invariants, unchanged_route_hash=digest({n:h for n,h in before.items() if n not in selected}),
                removed_route_hashes={n:before[n] for n in selected},
                verification='Exact topology, placement, guide, special-route and unselected raw-wire encoding equality, before/after and ODB round trip.',
                production_config_sha256=sha(ROOT/'src/config.json'),
                acceptance='PENDING: full official detailed routing and fresh extracted all-corner timing/electrical checks, DRC, LVS, GDS and precheck.')
(RUN/'TRIAL-MANIFEST.json').write_text(json.dumps(manifest,indent=2)+'\n')
print(json.dumps(manifest,indent=2),flush=True)
