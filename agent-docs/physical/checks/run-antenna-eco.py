#!/usr/bin/env python3
"""Run pinned Classic with signal fanout repair before each detailed_route pass.

Invoke inside the pinned image with --flow ClassicFanout and the usual
LibreLane options. Keep the complete upstream routing / antenna loop,
report collection and all checkers. Emit the exact extended Tcl for review.
"""
import hashlib
import json
from pathlib import Path

from librelane.flows.classic import Classic, Flow
from librelane.steps import OpenROAD

PINNED_DRT = 'e7e4e4984dff976e96fdf42561b185000bc2a9a3a21553b9bc781cfaef94447f'
HOOK = Path(__file__).with_name('eco-antenna-loads.tcl').resolve()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def extend_route(original, hook):
    if sha(original) != PINNED_DRT:
        raise ValueError('Only the pinned LibreLane drt.tcl is supported')
    tcl = original.decode()
    setup = 'set i 0\n'
    call = '    log_cmd detailed_route {*}$args {*}$output_drc\n'
    if tcl.count(setup) != 1 or tcl.count(call) != 1:
        raise ValueError('Cannot identify the router entry points')
    # No replacement of any design checks, routing commands or stop criteria.
    tcl = tcl.replace(setup, (
        '# Chimaera 8x4 additions for incremental guide updates\n'
        'source $::env(SCRIPTS_DIR)/openroad/common/set_routing_layers.tcl\n'
        'source $::env(SCRIPTS_DIR)/openroad/common/set_layer_adjustments.tcl\n'
        + hook.decode() + '\n' + setup))
    tcl = tcl.replace(call, (
        '    antenna_loads::apply_splits $i "$::env(STEP_DIR)/$directory"\n' + call))
    return tcl.encode()


class DetailedRoutingWithFanout(OpenROAD.DetailedRouting):
    """Extend the existing detailed routing step, preserving its state contract."""

    def get_script_path(self):
        original = Path(super().get_script_path()).read_bytes()
        hook = HOOK.read_bytes()
        script = extend_route(original, hook)
        output = Path(self.step_dir) / 'drt-with-fanout.tcl'
        receipt = output.with_name('drt-eco.json')
        provenance = {
            'flow': 'ClassicFanout',
            'original_drt_sha256': sha(original),
            'eco_tcl_sha256': sha(hook),
            'launcher_sha256': sha(Path(__file__).read_bytes()),
            'executed_tcl_sha256': sha(script),
        }
        if not output.exists():
            with output.open('xb') as stream:
                stream.write(script)
            with receipt.open('x') as stream:
                json.dump(provenance, stream, indent=2)
                stream.write('\n')
        if output.read_bytes() != script or json.loads(receipt.read_text()) != provenance:
            raise ValueError('Detailed routing inputs changed')
        return str(output)


@Flow.factory.register()
class ClassicFanout(Classic):
    """Classic plus diode-aware splits in OpenROAD.DetailedRouting."""

    Steps = [DetailedRoutingWithFanout if step is OpenROAD.DetailedRouting else step
             for step in Classic.Steps]


if __name__ == '__main__':
    # Click snapshots the registered flows when the CLI is imported.
    from librelane.__main__ import cli

    if ClassicFanout.Steps.count(DetailedRoutingWithFanout) != 1 or (
        [s.id for s in ClassicFanout.Steps] != [s.id for s in Classic.Steps]
    ):
        raise RuntimeError('Unexpected Classic step sequence')
    cli()
