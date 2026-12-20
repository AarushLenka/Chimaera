"""Capture exit of exactly the launched flow and run the unmodified gate once."""
import datetime
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys

here = Path(__file__).resolve().parent
run = here.parent / 'g7b-fanout-antenna'
scope = here.parent.parent
root = scope.parents[1]
cid = (here/'launch.id').read_text().strip()
if not re.fullmatch('[0-9a-f]{64}',cid):
    raise SystemExit('invalid launch id')

def now():
    return datetime.datetime.now().astimezone().isoformat()

print(now(), 'waiting for',cid,flush=True)
wait = subprocess.run(['rtk','proxy','docker','wait',cid],capture_output=True,text=True)
print(now(),'wait command',wait.returncode,'container',wait.stdout.strip(),wait.stderr,flush=True)
if wait.returncode or not wait.stdout.strip().isdigit():
    raise SystemExit('container status unknown')
state = json.loads(subprocess.check_output(
    ['rtk','proxy','docker','inspect','--format','{{json .State}}',cid]))
with (here/'flow-exit.json').open('x') as f:
    json.dump(dict(id=cid,state=state,checked_at=now()),f,indent=2)
if state['Status']!='exited' or state['ExitCode']!=int(wait.stdout) or state['OOMKilled']:
    raise SystemExit('inconsistent exit status or OOM')
if not (run/'final/metrics.json').is_file():
    raise SystemExit('no final metrics')
result=run/'gate-result.json'
if result.exists():
    raise SystemExit('refusing to overwrite an existing gate result')
with (here/'gate-first.log').open('x') as log:
    rc=subprocess.run(['rtk','proxy','python3','-B',str(scope/'checks/gate-run.py'),
                       str(run),str(here.parent/'g4-eco4')],cwd=root,stdout=log,stderr=subprocess.STDOUT).returncode
if result.is_file():
    with result.open('rb') as src,(here/'gate-first.json').open('xb') as dst:
        shutil.copyfileobj(src,dst)
print(now(),'gate exit',rc,flush=True)
sys.exit(state['ExitCode'] or rc)
