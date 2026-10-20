"""Launch a verified candidate detached with persistent stage/result evidence."""
import datetime
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT=Path('/home/aarushlenka/GitRepos/Chimaera')
TAG=sys.argv[1] if len(sys.argv)>1 else 'cmos5l-load-isolation-decap-slots-20261017'
assert TAG in {'cmos5l-load-isolation-decap-slots-20261017','cmos5l-load-isolation-neighbours-20261017','cmos5l-load-isolation-signal-reroute-20261017'}
RUN=ROOT/'runs'/TAG
PREP=RUN/'prepared'
manifest=json.loads((RUN/'TRIAL-MANIFEST.json').read_text())
assert manifest['verification'].startswith('PASS:')
assert not manifest.get('launcher_pid')
assert (PREP/'PLACEMENT-PASS.txt').is_file()
for path,expected in [(PREP/'tt_um_chimaera.odb',manifest['prepared_odb_sha256']),
                      (ROOT/'src/config.json',manifest['production_config_sha256'])]:
    with path.open('rb') as f:
        assert hashlib.file_digest(f,'sha256').hexdigest()==expected
config=json.loads((ROOT/'.local-cmos5l'/f'{TAG}.json').read_text())
assert config==json.loads((ROOT/'runs/cmos5l-single-wire-20261016/resolved.json').read_text())
state={kind:str(PREP/f'tt_um_chimaera.{suffix}') for kind,suffix in
       [('odb','odb'),('def','def'),('nl','nl.v'),('pnl','pnl.v'),('sdc','sdc')]}
for path in state.values():
    assert Path(path).is_file() and Path(path).stat().st_size>0,path
old=json.loads((ROOT/'runs/cmos5l-single-wire-20261016/31-misc-reportmanufacturability/state_out.json').read_text())
for kind in ['json_h','vh']:
    state[kind]=old[kind]
state['metrics']={}
(PREP/'state_in.json').write_text(json.dumps(state,indent=2)+'\n')
# Preserve exact preparation/support scripts with this candidate.
scripts=['prepare-load-isolation-20261017.py','place-load-isolation-in-decaps.py',
         'verify-load-isolation-20261017.py','export-load-isolation-20261017.tcl',
         'run-load-isolation-20261017.sh','run-isolated-precheck-20261017.py',
         'finish-load-isolation-20261017.py','launch-load-isolation-20261017.py']
if TAG=='cmos5l-load-isolation-neighbours-20261017':
    scripts.extend(['prepare-congestion-neighbours-20261017.py','plan-congestion-neighbours-20261017.py','diagnose-eco-congestion-20261017.tcl'])
if TAG=='cmos5l-load-isolation-signal-reroute-20261017':
    scripts.extend(['prepare-signal-reroute-20261017.py'])
(RUN/'scripts').mkdir()
for name in scripts:
    (RUN/'scripts'/name).write_bytes((ROOT/'.local-cmos5l'/name).read_bytes())
manifest['flow_start']='OpenROAD.GlobalRouting'
manifest['flow_skip']=['OpenROAD.ResizerTimingPostGRT']
manifest['skip_reason']='Preserve the measured selective ECO; do not let estimated post-GRT resizer undo it. No validation/checker stage is skipped.'
manifest['source_config_equality']='Exact JSON equality with baseline resolved config; experimental 40% Metal2 reservation retained only in trial'
with (ROOT/'.local-cmos5l'/f'{TAG}.log').open('xb') as log:
    env=os.environ.copy()
    env['PATH']=str(ROOT/'.local-cmos5l/venv311/bin')+':'+env['PATH']
    process=subprocess.Popen(['rtk','proxy','bash',str(ROOT/'.local-cmos5l/run-load-isolation-20261017.sh'),TAG],
        cwd=ROOT,env=env,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
manifest['launcher_pid']=process.pid
manifest['launched_at']=datetime.datetime.now().astimezone().isoformat()
(RUN/'TRIAL-MANIFEST.json').write_text(json.dumps(manifest,indent=2)+'\n')
print(json.dumps({'pid':process.pid,'launched_at':manifest['launched_at'],'log':str(log.name)},indent=2))
