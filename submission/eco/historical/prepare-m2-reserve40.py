"""Prepare and launch one controlled official-flow Metal2 guide-capacity trial."""

import datetime
import hashlib
import json
import os
from pathlib import Path
import subprocess

ROOT = Path('/home/aarushlenka/GitRepos/Chimaera')
LOCAL = ROOT / '.local-cmos5l'
TAG = 'cmos5l-m2-reserve40-20261015'
TRIAL = ROOT / 'runs' / TAG
CONFIG = LOCAL / (TAG + '.json')
BASE = ROOT / 'runs/cmos5l-restart-20261014/resolved.json'
STATE = ROOT / 'src/runs/m3-capacity/06-openroad-stamidpnr-3/state_out.json'
ODB = ROOT / 'src/runs/m3-capacity/05-openroad-resizertimingpostgrt/tt_um_chimaera.odb'


def sha256(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


config = json.loads(BASE.read_text())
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
            'RUN_MCSTA', 'RUN_SPEF_EXTRACTION',
            'ERROR_ON_TR_DRC', 'ERROR_ON_MAGIC_DRC',
            'ERROR_ON_KLAYOUT_DRC', 'ERROR_ON_LVS_ERROR']:
    assert config[key], key
for key in ['OPENROAD_THREADS', 'STA_THREADS', 'KLAYOUT_DRC_THREADS']:
    assert config[key] == 12
assert subprocess.check_output(['rtk', 'proxy', 'git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip() == '37d8b0d2e2d83860124372055dcc88a9e522fdc5'
assert subprocess.check_output(['rtk', 'proxy', 'git', '-C', 'tt', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip() == 'd66cf179e7bc4d296362ab7e2e3b344dc3c4f665'
assert (LOCAL / 'pdk/ihp-sg13cmos5l/SOURCES').read_text().strip() == 'IHP-Open-PDK 2bbec755dc67ca3db0261c3d6163e15735d66710'
assert sha256(STATE) == '1abb895346257c88e1e41340c4bc693110cc35aeae1e546c1b3c2fa152c76c99'
assert sha256(ODB) == '33c3962516a04f3ccda40e84de0b19f45294e537f43cc67c2aa8d0ccc2c4cb34'
assert not TRIAL.exists(), 'Refusing to overwrite a run'
assert not CONFIG.exists(), 'Refusing to overwrite a config'

changes = {
    'GRT_LAYER_ADJUSTMENTS': [0.3, 0.4, 0, 0.3, 0.3],
    'DRT_SAVE_SNAPSHOTS': True,
    'DRT_SAVE_DRC_REPORT_ITERS': 1,
}
config.update(changes)
CONFIG.write_text(json.dumps(config, indent=2) + '\n')
TRIAL.mkdir()
manifest = {
    'prepared_at': datetime.datetime.now().astimezone().isoformat(),
    'hypothesis': 'Reserve additional Metal2 global-route capacity to reduce local detailed-route conflicts; causation remains unproven.',
    'initial_state': str(STATE),
    'initial_state_sha256': sha256(STATE),
    'initial_odb_sha256': sha256(ODB),
    'baseline_config_sha256': sha256(BASE),
    'production_config_sha256': sha256(ROOT / 'src/config.json'),
    'trial_config_sha256': sha256(CONFIG),
    'changes': changes,
    'acceptance': 'PENDING: zero global overflow, completed detailed routing, extracted all-corner STA and electrical checks, DRC, LVS, GDS, Tiny Tapeout precheck.',
}
(TRIAL / 'TRIAL-MANIFEST.json').write_text(json.dumps(manifest, indent=2) + '\n')
env = os.environ.copy()
env['PATH'] = str(LOCAL / 'venv311/bin') + ':' + env['PATH']
env['PDK_ROOT'] = str(LOCAL / 'pdk')
env['MPLCONFIGDIR'] = str(LOCAL / 'mpl')
with (LOCAL / (TAG + '.log')).open('xb') as logfile:
    process = subprocess.Popen(['rtk', 'proxy', 'bash', str(LOCAL / 'run-m2-reserve40.sh')],
                               cwd=ROOT, env=env, stdin=subprocess.DEVNULL,
                               stdout=logfile, stderr=subprocess.STDOUT,
                               start_new_session=True)
manifest['launcher_pid'] = process.pid
(TRIAL / 'TRIAL-MANIFEST.json').write_text(json.dumps(manifest, indent=2) + '\n')
print(json.dumps(manifest, indent=2))
