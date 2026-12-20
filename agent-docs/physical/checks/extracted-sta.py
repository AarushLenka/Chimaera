"""Extracted-parasitic signoff STA on a post-route state, inside the pinned container.

The Classic flow writes `final/metrics.json` in a truncated run from whatever the
last executed step reported, so a run stopped at DetailedRouting only has
estimated-parasitic timing. This runs the same RCX + STAPostPNR pair the full
flow uses, so the numbers compare directly to the packaged 6x4 signoff.

Usage (inside the container):
    python3 scoping/8x4/checks/extracted-sta.py <run-dir> <drt-step-name> <out-dir>
"""
import sys
from pathlib import Path

from librelane.common import Toolbox
from librelane.config import Config
from librelane.flows import Flow
from librelane.state import State
from librelane.steps.openroad import RCX, STAPostPNR

run = Path(sys.argv[1])
step = run / sys.argv[2]
out = Path(sys.argv[3])

config, _ = Config.load(
    str(run / 'resolved.json'),
    Flow.get_all_config_variables(Flow.factory.get('Classic')),
    pdk='ihp-sg13cmos5l',
    pdk_root='/work/.local-cmos5l/pdk',
    design_dir='/work/src',
)
state = State.loads((step / 'state_out.json').read_text())
toolbox = Toolbox(str(out / 'tmp'))

rcx_state = RCX(config=config, state_in=state).start(toolbox=toolbox, step_dir=str(out / 'rcx'))
print('spef', dict(rcx_state.get('spef') or {}), flush=True)

sta_state = STAPostPNR(config=config, state_in=rcx_state).start(
    toolbox=toolbox, step_dir=str(out / 'sta-postpnr')
)

for corner in config['STA_CORNERS']:
    print(corner, flush=True)
    for key in (
        'timing__setup__ws',
        'timing__hold__ws',
        'timing__setup__tns',
        'timing__hold__tns',
        'timing__setup_vio__count',
        'timing__hold_vio__count',
        'design__max_slew_violation__count',
        'design__max_cap_violation__count',
        'design__max_fanout_violation__count',
        'clock__skew__worst_setup',
    ):
        metric = f'{key}__corner:{corner}'
        if metric in sta_state.metrics:
            print(f'  {key} = {float(sta_state.metrics[metric])}')
