"""Launch the verified eight-resize trial once, detached with durable logs."""
import datetime
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess

ROOT = Path('/home/aarushlenka/GitRepos/Chimaera')
TAG = 'cmos5l-residual-sizing-20261019'
RUN = ROOT / 'runs' / TAG
manifest_path = RUN / 'TRIAL-MANIFEST.json'
manifest = json.loads(manifest_path.read_text())
assert manifest['verification'].startswith('PASS:') and not manifest.get('launcher_pid')
assert (RUN / 'prepared/PLACEMENT-PASS.txt').is_file()
for path, expected in [(RUN / 'prepared/tt_um_chimaera.odb', manifest['prepared_odb_sha256']),
                       (ROOT / 'src/config.json', manifest['production_config_sha256'])]:
    with path.open('rb') as f:
        assert hashlib.file_digest(f, 'sha256').hexdigest() == expected
config = json.loads((ROOT / '.local-cmos5l' / (TAG + '.json')).read_text())
assert config == json.loads((ROOT / 'runs/cmos5l-load-isolation-grt-to-drt-20261018/resolved.json').read_text())
for kind in ['nl', 'pnl']:
    path = RUN / 'prepared' / ('tt_um_chimaera.' + kind + '.v')
    assert path.is_file() and path.stat().st_size > 0
manifest['placement_check'] = 'PASS: official pinned OpenROAD check_placement -verbose'
manifest['source_image'] = 'ghcr.io/librelane/librelane@sha256:d109140b8f17fc54f4fca998beb8124f4949404ec52e339eebd2250854a18b5a'
manifest['openroad_commit'] = 'dcf36133a369abc8f3c5e5738cd4d82e4903c0e0'
scripts = RUN / 'scripts'
scripts.mkdir()
for name in ['prepare-residual-sizing-20261019.py', 'screen-residual-electrical-20261019.tcl',
             'screen-residual-electrical-20261019.log', 'export-load-isolation-20261017.tcl',
             'run-residual-sizing-20261019.sh', 'launch-residual-sizing-20261019.py',
             'run-isolated-precheck-20261017.py', 'finish-load-isolation-20261017.py']:
    shutil.copyfile(ROOT / '.local-cmos5l' / name, scripts / name)
manifest['screen_boundary'] = 'All three baseline setup/hold slacks reproduced exactly; eight stronger masters clear reported slew/cap on old extracted wires. This is sizing evidence only, not fresh routed signoff.'
with (ROOT / '.local-cmos5l' / (TAG + '.log')).open('xb') as log:
    env = os.environ.copy()
    env['PATH'] = str(ROOT / '.local-cmos5l/venv311/bin') + ':' + env['PATH']
    p = subprocess.Popen(['rtk', 'proxy', 'bash', str(ROOT / '.local-cmos5l/run-residual-sizing-20261019.sh')],
        cwd=ROOT, env=env, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
manifest['launcher_pid'] = p.pid
manifest['launched_at'] = datetime.datetime.now().astimezone().isoformat()
manifest_path.write_text(json.dumps(manifest, indent=2) + '\n')
print(json.dumps({k: manifest[k] for k in ['launcher_pid', 'launched_at', 'flow_start', 'placement_check']}, indent=2))
