"""Launch only the verified new checkpoint trial, with durable provenance."""
import datetime
import hashlib
import json
import os
from pathlib import Path
import subprocess

ROOT=Path('/home/aarushlenka/GitRepos/Chimaera')
TAG='cmos5l-load-isolation-grt-to-drt-20261018'
RUN=ROOT/'runs'/TAG
manifest=json.loads((RUN/'TRIAL-MANIFEST.json').read_text())
assert manifest['verification'].startswith('PASS:')
assert not manifest.get('launcher_pid')
for path,expected in [(RUN/'prepared/tt_um_chimaera.odb',manifest['prepared_odb_sha256']), (ROOT/'src/config.json',manifest['production_config_sha256'])]:
    with path.open('rb') as f:
        assert hashlib.file_digest(f,'sha256').hexdigest()==expected
assert json.loads((ROOT/'.local-cmos5l'/f'{TAG}.json').read_text())==json.loads((ROOT/'runs/cmos5l-single-wire-20261016/resolved.json').read_text())
with (ROOT/'.local-cmos5l'/f'{TAG}.log').open('xb') as log:
    env=os.environ.copy()
    env['PATH']=str(ROOT/'.local-cmos5l/venv311/bin')+':'+env['PATH']
    process=subprocess.Popen(['rtk','proxy','bash',str(ROOT/'.local-cmos5l/run-grt-to-drt-20261018.sh')],cwd=ROOT,env=env,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
manifest['launcher_pid']=process.pid
manifest['launched_at']=datetime.datetime.now().astimezone().isoformat()
(RUN/'TRIAL-MANIFEST.json').write_text(json.dumps(manifest,indent=2)+'\n')
print(json.dumps({k:manifest[k] for k in ['launcher_pid','launched_at','flow_start','verification']},indent=2))
