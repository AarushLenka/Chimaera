"""Pinned-container preparation of fresh GRT guides for the verified fanout ECO.

This does not run detailed routing. It checks that GRT preserves the original
physical/netlist invariants before a separate full signoff run is permitted.
"""
import hashlib
import json
from pathlib import Path
import sys
import subprocess
from librelane.common import Toolbox
from librelane.config import Config
from librelane.flows import Flow
from librelane.state import State
from librelane.steps.openroad import GlobalRouting, STAMidPNR, CheckAntennas

root = Path('/home/aarushlenka/GitRepos/Chimaera')
parent = root / globals().get('PARENT_RELATIVE', '.local-cmos5l/custom-gds-fanout-timing-v2-20261020')
trial = Path(sys.argv[1])
summary = json.loads((parent / 'SCREEN-RESULT.json').read_text())
for corner in summary['corners'].values():
    assert corner['timing__setup__ws'] >= 0 and corner['timing__hold__ws'] >= 0
    assert all(value == 0 for key, value in corner.items() if key.endswith(('__count', '__tns')))
config, _ = Config.load(str(parent / 'resolved.json'), Flow.get_all_config_variables(Flow.factory.get('Classic')),
    pdk='ihp-sg13cmos5l', pdk_root=str(root / '.local-cmos5l/pdk'), design_dir=str(root / 'src'))
assert config['CLOCK_PERIOD'] == 20 and list(map(float, config['DIE_AREA'])) == [0, 0, 1289.28, 710.64]
state = State.loads((parent / 'state_in.json').read_text())
initial = Path(state['odb'])
assert hashlib.sha256(initial.read_bytes()).hexdigest() == summary['prepared_odb_sha256']
source_odb = initial
(trial / 'resolved.json').write_text(config.dumps())
if globals().get('RIPUP_ALL_SIGNAL_ROUTES', False):
    # The incremental trial measured 1,355 overflowing edges while routing only
    # 1,118 changed nets around the retained detailed wires. Test a fresh route
    # in a separate checkpoint, without changing placement or capacity limits.
    ripup = trial / 'prepare-fresh-route.py'
    ripup.write_text('''import odb, hashlib, json, sys
from pathlib import Path
db=odb.dbDatabase.create(); odb.read_db(db,sys.argv[1]); b=db.getChip().getBlock()
removed=[]
for n in b.getNets():
 if n.getWire() and not n.isSpecial() and n.getSigType() in {'SIGNAL','CLOCK'}:
  w=n.getWire(); removed.append(dict(net=n.getName(),type=n.getSigType(),wire_sha256=hashlib.sha256(json.dumps([(w.getOpcode(i),w.getData(i)) for i in range(w.length())]).encode()).hexdigest()))
  odb.dbWire.destroy(w)
assert removed
odb.write_db(db,sys.argv[2]); odb.write_def(b,sys.argv[3])
Path(sys.argv[4]).write_text(json.dumps(dict(boundary='UNROUTED_DIAGNOSTIC',removed_routes=removed),indent=2)+'\\n')
''')
    fresh = trial / 'fresh-route.odb'
    fresh_def = trial / 'fresh-route.def'
    with (trial / 'prepare-fresh-route.log').open('x') as log:
        subprocess.run(['openroad', '-exit', '-python', str(ripup), str(initial), str(fresh), str(fresh_def),
            str(trial / 'ROUTE-RIPUP.json')], check=True, stdout=log, stderr=subprocess.STDOUT)
    state = State(state, overrides={'odb': str(fresh), 'def': str(fresh_def)})
    # State's JSON loader validates and restores its typed path objects.
    state = State.loads(state.dumps())
    initial = fresh
    (trial / 'fresh-route-state.json').write_text(state.dumps())
toolbox = Toolbox(str(trial / 'tmp'))
reuse = globals().get('REUSE_GRT_RELATIVE')
if reuse:
    previous = root / reuse
    assert previous.is_relative_to(root / '.local-cmos5l')
    initial = previous / 'fresh-route.odb'
    state = State.loads((previous / '01-global-routing/state_out.json').read_text())
    grt_state_path = previous / '01-global-routing/state_out.json'
else:
    state = GlobalRouting(config=config, state_in=state).start(toolbox=toolbox, step_dir=str(trial / '01-global-routing'))
    grt_state_path = trial / '01-global-routing/state_out.json'
# Compare original instances, logical pins, raw wires, power routes, die and port
# geometry between the exact input and official GRT output, using OpenDB only.
probe = trial / 'check-grt-invariants.py'
probe.write_text('''import odb, hashlib, json, sys
from pathlib import Path
def digest(v): return hashlib.sha256(json.dumps(v,sort_keys=True).encode()).hexdigest()
def rect(b): return [b.xMin(),b.yMin(),b.xMax(),b.yMax()]
def get(path):
 db=odb.dbDatabase.create(); odb.read_db(db,path); b=db.getChip().getBlock()
 cells=sorted((i.getName(),i.getMaster().getName(),i.getOrigin(),i.getOrient(),i.getPlacementStatus(),sorted((t.getMTerm().getName(),t.getNet().getName() if t.getNet() else None) for t in i.getITerms())) for i in b.getInsts())
 wires=[]; specials=[]
 for n in b.getNets():
  w=n.getWire(); wires.append((n.getName(),[(w.getOpcode(i),w.getData(i)) for i in range(w.length())] if w else None))
  for sw in n.getSWires():
   for box in sw.getWires():
    v=(box.getTechVia() or box.getBlockVia()) if box.isVia() else None
    specials.append((n.getName(),rect(box),v.getName() if v else box.getTechLayer().getName()))
 ports=sorted((t.getName(),t.getIoType(),t.getSigType(),t.getNet().getName() if t.getNet() else None,sorted((box.getTechLayer().getName(),rect(box)) for p in t.getBPins() for box in p.getBoxes())) for t in b.getBTerms())
 result=dict(cells=digest(cells),wires=digest(sorted(wires)),special=digest(sorted(specials)),ports=digest(ports),die=rect(b.getDieArea()))
 odb.dbDatabase.destroy(db); return result
a=get(sys.argv[1]); b=get(sys.argv[2]); source=get(sys.argv[4])
assert a==b,(a,b)
assert all(a[k]==source[k] for k in a if k!='wires'), 'Route preparation changed non-wire geometry or topology'
Path(sys.argv[3]).write_text(json.dumps(dict(result='PASS',invariants=a,source_non_wire_invariants='PASS'),indent=2)+'\\n')
''')
with (trial / 'GRT-INVARIANTS.log').open('x') as log:
    subprocess.run(['openroad', '-exit', '-python', str(probe), str(initial), str(state['odb']), str(trial / 'GRT-INVARIANTS.json'), str(source_odb)], check=True, stdout=log, stderr=subprocess.STDOUT)
result = dict(boundary='GLOBAL_ROUTE_ESTIMATES_NOT_EXTRACTED', initial_odb_sha256=hashlib.sha256(initial.read_bytes()).hexdigest(),
    eco_odb_sha256=summary['prepared_odb_sha256'], reused_grt=str(grt_state_path) if reuse else None,
    odb_sha256=hashlib.sha256(Path(state['odb']).read_bytes()).hexdigest(), state=str(grt_state_path), corners={})
for corner in summary['corners']:
    checked = STAMidPNR(config=config.copy(PNR_CORNERS=[corner], DEFAULT_CORNER=corner), state_in=state).start(
        toolbox=toolbox, step_dir=str(trial / 'estimated-all-corner-screen' / corner))
    result['corners'][corner] = {key: float(checked.metrics[f'{key}__corner:{corner}']) for key in summary['corners'][corner]}
antenna = CheckAntennas(config=config, state_in=state).start(toolbox=toolbox, step_dir=str(trial / 'fresh-antenna-check'))
result['antenna'] = {key: float(value) for key, value in antenna.metrics.items() if 'antenna' in key}
assert hashlib.sha256(source_odb.read_bytes()).hexdigest() == summary['prepared_odb_sha256']
(trial / 'SCREEN-RESULT.json').write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps(result, indent=2), flush=True)
