"""Use verified GRT checkpoint before mixed-mode pre-DRT antenna wire creation."""
import collections
import datetime
import hashlib
import json
from pathlib import Path
import shutil
import odb

ROOT=Path('/home/aarushlenka/GitRepos/Chimaera')
PARENT=ROOT/'runs/cmos5l-load-isolation-signal-reroute-20261017'
TAG='cmos5l-load-isolation-grt-to-drt-20261018'
RUN=ROOT/'runs'/TAG
assert not RUN.exists(), 'Never overwrite an existing trial'
assert not (ROOT/'.local-cmos5l'/f'{TAG}.json').exists()

def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()

def digest(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True).encode()).hexdigest()

def rect(box):
    return [box.xMin(),box.yMin(),box.xMax(),box.yMax()]

def invariants(block):
    instances=sorted((i.getName(),i.getMaster().getName(),i.getOrigin(),i.getOrient(),i.getPlacementStatus()) for i in block.getInsts())
    nets=sorted((n.getName(),n.getSigType(),sorted((t.getInst().getName(),t.getMTerm().getName()) for t in n.getITerms()),sorted(t.getName() for t in n.getBTerms())) for n in block.getNets())
    special=[]
    for n in block.getNets():
        for w in n.getSWires():
            for b in w.getWires():
                via=(b.getTechVia() or b.getBlockVia()) if b.isVia() else None
                special.append((n.getName(),rect(b),b.isVia(),via.getName() if via else b.getTechLayer().getName(),list(b.getViaXY()) if via else None))
    return dict(instances=digest(instances),topology=digest(nets),special_routes=digest(sorted(special)),die=rect(block.getDieArea()))

manifest=json.loads((PARENT/'TRIAL-MANIFEST.json').read_text())
config=json.loads((PARENT/'resolved.json').read_text())
assert config==json.loads((ROOT/'runs/cmos5l-single-wire-20261016/resolved.json').read_text())
assert config['DIE_AREA']==[0,0,1289.28,710.64] and config['CLOCK_PERIOD']==20
assert config['GRT_ALLOW_CONGESTION'] is False
assert config['DRT_ANTENNA_REPAIR_ITERS']==3
assert config['RT_MIN_LAYER']=='Metal2' and config['RT_MAX_LAYER']=='Metal4'
for k in ['SETUP','HOLD','MAX_SLEW','MAX_CAP']:
    assert config[k+'_VIOLATION_CORNERS']==['*']
for k in ['RUN_MAGIC_DRC','RUN_KLAYOUT_DRC','RUN_LVS','RUN_MCSTA','RUN_SPEF_EXTRACTION','ERROR_ON_TR_DRC','ERROR_ON_MAGIC_DRC','ERROR_ON_KLAYOUT_DRC','ERROR_ON_LVS_ERROR']:
    assert config[k],k
assert sha(ROOT/'src/config.json')==manifest['production_config_sha256']
state=json.loads((PARENT/'01-openroad-globalrouting/state_out.json').read_text())
before_db=odb.dbDatabase.create()
odb.read_db(before_db,str(PARENT/'prepared/tt_um_chimaera.odb'))
expected=invariants(before_db.getChip().getBlock())
odb.dbDatabase.destroy(before_db)
db=odb.dbDatabase.create()
odb.read_db(db,state['odb'])
b=db.getChip().getBlock()
measured=invariants(b)
assert measured==expected,(expected,measured)
assert measured['die']==[0,0,1289280,710640]
clock_hashes={}
for name,expected_hash in manifest['protected_clock_route_hashes'].items():
    n=b.findNet(name); w=n.getWire()
    assert w
    got=digest([(w.getOpcode(i),w.getData(i)) for i in range(w.length())])
    assert got==expected_hash,name
    clock_hashes[name]=got
signal_wires=[n.getName() for n in b.getNets() if n.getSigType()=='SIGNAL' and n.getWire()]
assert not signal_wires,signal_wires[:10]
assert len(clock_hashes)==458
assert sum(1 for i in b.getInsts() if i.findITerm('CLK'))==5827
prepared=RUN/'prepared'; prepared.mkdir(parents=True)
new_state={}
sources={}
for kind,value in state.items():
    if kind=='metrics': continue
    src=Path(value)
    assert src.is_file() and src.stat().st_size
    dst=prepared/src.name
    assert not dst.exists()
    shutil.copyfile(src,dst)
    assert sha(src)==sha(dst)
    new_state[kind]=str(dst)
    sources[kind]=dict(path=str(src),sha256=sha(src))
new_state['metrics']={}
(prepared/'state_in.json').write_text(json.dumps(new_state,indent=2)+'\n')
(ROOT/'.local-cmos5l'/f'{TAG}.json').write_text(json.dumps(config,indent=2)+'\n')
out=dict(prepared_at=datetime.datetime.now().astimezone().isoformat(),parent_trial=str(PARENT),
    parent_manifest_sha256=sha(PARENT/'TRIAL-MANIFEST.json'),baseline_archive_sha256=manifest['archive_sha256'],
    production_config_sha256=manifest['production_config_sha256'],sources=sources,invariants=measured,
    protected_clock_routes=458,traced_sequential_clock_sinks=5827,signal_raw_wires=0,
    prepared_odb_sha256=sha(prepared/'tt_um_chimaera.odb'),
    verification='PASS: exact source checkpoint copies; original candidate topology, all cell attributes, clock wire encodings and power special routes unchanged',
    flow_start='OpenROAD.DetailedRouting',flow_skip=[],
    reason='Pre-DRT repair_antennas selected detailed-route mode with only retained clock wires and generated raw wires on 42231 signal nets before DRT. Test original zero-overflow GRT checkpoint without those pre-DRT mutations; official DRT post-route antenna checks/repair remain enabled for three rounds.',
    antenna_boundary='Pre-DRT antenna stage excluded by checkpoint selection; no final antenna checker or repair bypass. All final extraction, all-corner timing/electrical and physical checkers remain required.',
    source_config_equality='Exact JSON equality with single-wire routed baseline actual resolved config; experimental Metal2 reservation remains trial-only')
(RUN/'TRIAL-MANIFEST.json').write_text(json.dumps(out,indent=2)+'\n')
(RUN/'scripts').mkdir()
for name in ['prepare-grt-to-drt-20261018.py','run-grt-to-drt-20261018.sh','launch-grt-to-drt-20261018.py','run-isolated-precheck-20261017.py','finish-load-isolation-20261017.py','inspect-pin-access-20261018.py','trace-access-points-20261018.py','summarize-route-state-20261018.py']:
    shutil.copyfile(ROOT/'.local-cmos5l'/name,RUN/'scripts'/name)
print(json.dumps(out,indent=2))
