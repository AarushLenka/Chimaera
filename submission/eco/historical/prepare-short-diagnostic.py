"""Launch a reproducible official-flow routing diagnostic without RTL changes."""

import datetime
import hashlib
import json
import os
from pathlib import Path
import subprocess

ROOT = Path('/home/aarushlenka/GitRepos/Chimaera')
LOCAL = ROOT / '.local-cmos5l'
ORIGINAL = ROOT / 'runs/cmos5l-restart-20261014'
TRIAL = ROOT / 'runs/cmos5l-shorts-diagnostic-20261015'
STATE = ROOT / 'src/runs/m3-capacity/06-openroad-stamidpnr-3/state_out.json'
ODB = ROOT / 'src/runs/m3-capacity/05-openroad-resizertimingpostgrt/tt_um_chimaera.odb'
CONFIG = LOCAL / 'shorts-diagnostic-20261015.json'


def sha256(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


config = json.loads((ORIGINAL / 'resolved.json').read_text())
assert config['DIE_AREA'] == [0, 0, 1289.28, 710.64]
assert config['CLOCK_PERIOD'] == 20
assert config['RT_MIN_LAYER'] == 'Metal2'
assert config['RT_MAX_LAYER'] == 'Metal4'
assert config['GRT_ADJUSTMENT'] == 0
assert config['GRT_LAYER_ADJUSTMENTS'] == [0.3, 0.3, 0, 0.3, 0.3]
assert config['GRT_ALLOW_CONGESTION'] is False
corners = {'nom_slow_1p08V_125C', 'nom_fast_1p32V_m40C', 'nom_typ_1p20V_25C'}
assert set(config['PNR_CORNERS']) == corners
assert set(config['STA_CORNERS']) == corners
for kind in ['SETUP', 'HOLD', 'MAX_SLEW', 'MAX_CAP']:
    assert config[kind + '_VIOLATION_CORNERS'] == ['*']
for key in ['RUN_MAGIC_DRC', 'RUN_KLAYOUT_DRC', 'RUN_LVS',
            'ERROR_ON_TR_DRC', 'ERROR_ON_MAGIC_DRC',
            'ERROR_ON_KLAYOUT_DRC', 'ERROR_ON_LVS_ERROR']:
    assert config[key]
for key in ['OPENROAD_THREADS', 'STA_THREADS', 'KLAYOUT_DRC_THREADS']:
    assert config[key] == 12
assert subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip() == '37d8b0d2e2d83860124372055dcc88a9e522fdc5'
assert subprocess.check_output(['git', '-C', 'tt', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip() == 'd66cf179e7bc4d296362ab7e2e3b344dc3c4f665'
assert (LOCAL / 'pdk/ihp-sg13cmos5l/SOURCES').read_text().strip() == 'IHP-Open-PDK 2bbec755dc67ca3db0261c3d6163e15735d66710'
assert sha256(STATE) == '1abb895346257c88e1e41340c4bc693110cc35aeae1e546c1b3c2fa152c76c99'
assert sha256(ODB) == '33c3962516a04f3ccda40e84de0b19f45294e537f43cc67c2aa8d0ccc2c4cb34'
assert not TRIAL.exists(), 'Refusing to overwrite a trial'
assert not CONFIG.exists(), 'Refusing to overwrite a trial config'

# These are diagnostic output controls and an iteration bound, not timing
# relaxations. The ordinary DRC checker remains enabled and rejects shorts.
config['DRT_SAVE_SNAPSHOTS'] = True
config['DRT_SAVE_DRC_REPORT_ITERS'] = 1
config['DRT_OPT_ITERS'] = 55
CONFIG.write_text(json.dumps(config, indent=2) + '\n')
TRIAL.mkdir()
manifest = {
    'started_at': datetime.datetime.now().astimezone().isoformat(),
    'original_run': str(ORIGINAL),
    'initial_state': str(STATE),
    'initial_state_sha256': sha256(STATE),
    'initial_odb': str(ODB),
    'initial_odb_sha256': sha256(ODB),
    'original_resolved_sha256': sha256(ORIGINAL / 'resolved.json'),
    'trial_config_sha256': sha256(CONFIG),
    'production_config_sha256': sha256(ROOT / 'src/config.json'),
    'changes': {'DRT_SAVE_SNAPSHOTS': True,
                'DRT_SAVE_DRC_REPORT_ITERS': 1, 'DRT_OPT_ITERS': 55},
    'acceptance': 'INCOMPLETE: diagnostic replay; all final signoff evidence required',
}
env = os.environ.copy()
env['PATH'] = str(LOCAL / 'venv311/bin') + ':' + env['PATH']
env['PDK_ROOT'] = str(LOCAL / 'pdk')
env['MPLCONFIGDIR'] = str(LOCAL / 'mpl')
with (LOCAL / 'shorts-diagnostic-20261015.log').open('xb') as logfile:
    process = subprocess.Popen(['bash', str(LOCAL / 'run-short-diagnostic.sh')],
                               cwd=ROOT, env=env, stdin=subprocess.DEVNULL,
                               stdout=logfile, stderr=subprocess.STDOUT,
                               start_new_session=True)
manifest['launcher_pid'] = process.pid
(TRIAL / 'DIAGNOSTIC-MANIFEST.json').write_text(json.dumps(manifest, indent=2) + '\n')
print(json.dumps(manifest, indent=2))
