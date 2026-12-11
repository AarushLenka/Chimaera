"""Pinned-container diagnostic of a fanout-split ODB; never enters routing."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from librelane.common import Toolbox
from librelane.config import Config
from librelane.flows import Flow
from librelane.state import State
from librelane.steps.openroad import STAMidPNR

root = Path('/home/aarushlenka/GitRepos/Chimaera')
parent = root / globals().get('PARENT_RELATIVE', '.local-cmos5l/custom-gds-fanout-buf2-radius100-screen-20261020')
base = root / 'runs/cmos5l-residual-sizing-20261019'
trial = Path(sys.argv[1])
plan = json.loads((parent / 'PLAN.json').read_text())
odb = parent / 'prepared/tt_um_chimaera.odb'
assert hashlib.sha256(odb.read_bytes()).hexdigest() == plan['prepared_odb_sha256']
config, _ = Config.load(str(base / 'resolved.json'), Flow.get_all_config_variables(Flow.factory.get('Classic')),
    pdk='ihp-sg13cmos5l', pdk_root=str(root / '.local-cmos5l/pdk'), design_dir=str(root / 'src'))
assert config['CLOCK_PERIOD'] == 20 and list(map(float, config['DIE_AREA'])) == [0, 0, 1289.28, 710.64]
(trial / 'resolved.json').write_text(config.dumps())
tcl = trial / 'placement-export.tcl'
tcl.write_text(f'''read_db {odb}
check_placement -verbose
write_verilog {trial}/tt_um_chimaera.nl.v
write_verilog -include_pwr_gnd {trial}/tt_um_chimaera.pnl.v
puts PLACEMENT_AND_EXPORT_PASS
''')
with (trial / 'placement-export.log').open('x') as log:
    subprocess.run(['openroad', '-exit', str(tcl)], check=True, stdout=log, stderr=subprocess.STDOUT)
state = State.loads(json.dumps({'odb': str(odb), 'def': str(parent / 'prepared/tt_um_chimaera.def'),
    'sdc': str(base / 'final/sdc/tt_um_chimaera.sdc'), 'nl': str(trial / 'tt_um_chimaera.nl.v'),
    'pnl': str(trial / 'tt_um_chimaera.pnl.v'), 'metrics': {}}))
(trial / 'state_in.json').write_text(state.dumps())
toolbox = Toolbox(str(trial / 'tmp'))
result = dict(boundary='PLACEMENT_ESTIMATES_ONLY_NOT_ROUTED_OR_EXTRACTED', prepared_odb_sha256=plan['prepared_odb_sha256'],
    added_cells=len(plan['operations']), added_buffers=sum(o['master'].startswith('sg13cmos5l_buf_') for o in plan['operations']),
    added_delay_cells=sum(o['master'].startswith('sg13cmos5l_dlygate') for o in plan['operations']), corners={})
for corner in ('nom_fast_1p32V_m40C', 'nom_slow_1p08V_125C', 'nom_typ_1p20V_25C'):
    checked = STAMidPNR(config=config.copy(PNR_CORNERS=[corner], DEFAULT_CORNER=corner), state_in=state).start(
        toolbox=toolbox, step_dir=str(trial / 'estimated-all-corner-screen' / corner))
    keys = ('timing__setup__ws', 'timing__hold__ws', 'timing__setup__tns', 'timing__hold__tns',
        'timing__setup_vio__count', 'timing__hold_vio__count', 'design__max_slew_violation__count',
        'design__max_cap_violation__count', 'design__max_fanout_violation__count')
    result['corners'][corner] = {k: float(checked.metrics[f'{k}__corner:{corner}']) for k in keys}
assert hashlib.sha256(odb.read_bytes()).hexdigest() == plan['prepared_odb_sha256']
with (trial / 'SCREEN-RESULT.json').open('x') as stream:
    json.dump(result, stream, indent=2, allow_nan=False)
    stream.write('\n')
print(json.dumps(result, indent=2), flush=True)
