"""All-corner STA on a post-CTS state, run inside the pinned LibreLane container.

The Classic flow's mid-PNR STA step reports only one corner per invocation, so the
G2 kill criterion (slow-corner setup slack) cannot be read from it. This reuses
the same STAMidPNR step the repo already drives per-corner in
`scripts/screen-post-route-eco.py`, one invocation per corner, and writes a small
summary JSON.

Usage (inside the container):
    python3 scoping/8x4/checks/all-corner-sta.py <run-dir-or-step-dir> <out-dir>
"""
import json
import sys
from pathlib import Path

from librelane.common import Toolbox
from librelane.config import Config
from librelane.flows import Flow
from librelane.state import State
from librelane.steps.openroad import STAMidPNR

source = Path(sys.argv[1])
out = Path(sys.argv[2])
run = source.parent if (source / 'state_out.json').is_file() else source
step = source if (source / 'state_out.json').is_file() else run / '38-openroad-stamidpnr-2'

config, _ = Config.load(
    str(run / 'resolved.json'),
    Flow.get_all_config_variables(Flow.factory.get('Classic')),
    pdk='ihp-sg13cmos5l',
    pdk_root='/work/.local-cmos5l/pdk',
    design_dir='/work/src',
)
state = State.loads((step / 'state_out.json').read_text())
toolbox = Toolbox(str(out / 'tmp'))

keys = (
    'timing__setup__ws',
    'timing__hold__ws',
    'timing__setup__tns',
    'timing__hold__tns',
    'timing__setup_vio__count',
    'timing__hold_vio__count',
    'design__max_slew_violation__count',
    'design__max_cap_violation__count',
    'design__max_fanout_violation__count',
)
clock_keys = ('clock__skew__worst_setup', 'clock__skew__worst_hold')

summary = dict(
    source_state=str(step / 'state_out.json'),
    odb=str(state['odb']),
    die_area=list(map(float, config['DIE_AREA'])),
    clock_period=float(config['CLOCK_PERIOD']),
    corners={},
)
for corner in config['STA_CORNERS']:
    step_dir = out / 'sta' / corner
    assert not step_dir.exists(), f'{step_dir} already exists'
    checked = STAMidPNR(
        config=config.copy(PNR_CORNERS=[corner], DEFAULT_CORNER=corner),
        state_in=state,
    ).start(toolbox=toolbox, step_dir=str(step_dir))
    record = {}
    for key in keys:
        metric = f'{key}__corner:{corner}'
        if metric in checked.metrics:
            record[key] = float(checked.metrics[metric])
    for key in clock_keys:
        metric = f'{key}__corner:{corner}'
        if metric in checked.metrics:
            record[key] = float(checked.metrics[metric])
    summary['corners'][corner] = record
    print(corner, json.dumps(record), flush=True)

(out / 'ALL-CORNER-STA.json').write_text(json.dumps(summary, indent=2) + '\n')
print('wrote', out / 'ALL-CORNER-STA.json', flush=True)
