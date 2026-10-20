"""Run unchanged pinned TT precheck with isolated reports and pinned DRC binary."""
import datetime
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT=Path('/home/aarushlenka/GitRepos/Chimaera')
RUN=ROOT/'runs'/(sys.argv[1] if len(sys.argv)>1 else 'cmos5l-load-isolation-decap-slots-20261017')
GDS=RUN/'final/gds/tt_um_chimaera.gds'
if not GDS.is_file() or GDS.stat().st_size==0:
    (RUN/'PRECHECK-NOT-RUN.json').write_text(json.dumps({'status':'INCOMPLETE','reason':'No final GDS; precheck not run'})+'\n')
    sys.exit(2)
WORK=RUN/'precheck-work'
assert not WORK.exists()
WORK.mkdir()
shutil.copytree(ROOT/'tt/precheck',WORK/'precheck',ignore=shutil.ignore_patterns('__pycache__','reports'))
(WORK/'precheck/reports').mkdir()
(WORK/'tech').symlink_to(ROOT/'tt/tech',target_is_directory=True)
(WORK/'bin').mkdir()
wrapper=WORK/'bin/klayout'
wrapper.write_text('''#!/usr/bin/env bash
set -euo pipefail
rtk proxy docker run --rm --user 1000:1000 \\
  -e QT_QPA_PLATFORM=offscreen \\
  -e PDK_ROOT=/home/aarushlenka/GitRepos/Chimaera/.local-cmos5l/pdk \\
  -e PDK=ihp-sg13cmos5l \\
  -v /home/aarushlenka/GitRepos/Chimaera:/home/aarushlenka/GitRepos/Chimaera \\
  -w "$PWD" ghcr.io/librelane/librelane@sha256:d109140b8f17fc54f4fca998beb8124f4949404ec52e339eebd2250854a18b5a \\
  klayout "$@"
''')
wrapper.chmod(0o755)
with GDS.open('rb') as f:
    gds_hash=hashlib.file_digest(f,'sha256').hexdigest()
provenance={'started_at':datetime.datetime.now().astimezone().isoformat(),
    'gds':str(GDS),'gds_sha256':gds_hash,
    'support_tools_commit':subprocess.check_output(['rtk','proxy','git','-C',str(ROOT/'tt'),'rev-parse','HEAD'],text=True).strip(),
    'python':sys.version,'packages':{p:importlib.metadata.version(p) for p in ['gdstk','klayout','PyYAML']},
    'drc_binary':'Pinned LibreLane image KLayout 0.30.9; Python layout API uses archived host package versions',
    'script_hashes':{str(p.relative_to(WORK)):hashlib.sha256(p.read_bytes()).hexdigest() for p in (WORK/'precheck').rglob('*') if p.is_file()}}
(WORK/'PROVENANCE.json').write_text(json.dumps(provenance,indent=2)+'\n')
env=os.environ.copy()
env['PATH']=str(WORK/'bin')+':'+env['PATH']
env['PDK_ROOT']=str(ROOT/'.local-cmos5l/pdk')
env['PDK']='ihp-sg13cmos5l'
with (WORK/'precheck.log').open('x') as log:
    result=subprocess.run(['rtk','proxy',str(ROOT/'.local-cmos5l/venv311/bin/python'),str(WORK/'precheck/precheck.py'),
        '--gds',str(GDS),'--tech','ihp-sg13cmos5l'],cwd=WORK/'precheck',env=env,stdout=log,stderr=subprocess.STDOUT)
provenance['finished_at']=datetime.datetime.now().astimezone().isoformat()
provenance['exit_code']=result.returncode
(WORK/'PROVENANCE.json').write_text(json.dumps(provenance,indent=2)+'\n')
print(json.dumps({'precheck_exit_code':result.returncode,'reports':str(WORK/'precheck/reports')},indent=2))
sys.exit(result.returncode)
