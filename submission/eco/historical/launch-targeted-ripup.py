"""Start the validated official-flow reroute detached with persistent logs."""
import datetime
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess

root = Path('/home/aarushlenka/GitRepos/Chimaera')
parser = argparse.ArgumentParser()
mode = parser.add_mutually_exclusive_group()
mode.add_argument('--post-antenna-cover', action='store_true')
mode.add_argument('--single-wire', action='store_true')
args = parser.parse_args()
tag = 'cmos5l-postantenna-cover-20261016' if args.post_antenna_cover else 'cmos5l-targeted-ripup-20261016'
if args.single_wire:
    tag = 'cmos5l-single-wire-20261016'
manifest_path = root/'runs'/tag/'TRIAL-MANIFEST.json'
manifest = json.loads(manifest_path.read_text())
assert 'launcher_pid' not in manifest, 'Trial already launched'
assert manifest['verification'].startswith('Exact topology')
config_path = root/'.local-cmos5l'/(tag+'.json')
baseline = 'cmos5l-targeted-ripup-20261016' if args.post_antenna_cover else 'cmos5l-m2-reserve40-20261015'
if args.single_wire:
    baseline = 'cmos5l-postantenna-cover-20261016'
assert json.loads(config_path.read_text()) == json.loads((root/'runs'/baseline/'resolved.json').read_text())
for path, expected in [(root/'runs'/tag/'prepared/tt_um_chimaera.odb',manifest['prepared_odb_sha256']),
                       (root/'src/config.json',manifest['production_config_sha256'])]:
    with path.open('rb') as stream:
        assert hashlib.file_digest(stream,'sha256').hexdigest() == expected
with (root/'.local-cmos5l'/(tag+'.log')).open('xb') as log:
    env = os.environ.copy()
    env['PATH'] = str(root/'.local-cmos5l/venv311/bin')+':'+env['PATH']
    process = subprocess.Popen(['rtk','proxy','bash',str(root/'.local-cmos5l/run-targeted-ripup.sh'),tag],
                               cwd=root,env=env,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,
                               start_new_session=True)
manifest['launched_at'] = datetime.datetime.now().astimezone().isoformat()
manifest['launcher_pid'] = process.pid
manifest_path.write_text(json.dumps(manifest,indent=2)+'\n')
print(json.dumps(dict(pid=process.pid, launched_at=manifest['launched_at'], log=str(log.name))))
