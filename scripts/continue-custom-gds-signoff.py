#!/usr/bin/env python3
"""Detached, gated routing/signoff continuation of a passing fanout GRT screen.

Never replaces submission/, commits, pushes, or submits. Stops at the first
failed gate. Every physical flow uses a new directory and the pinned image.
"""
import argparse
import datetime
import hashlib
import importlib.metadata
import json
import os
import re
from pathlib import Path
import shutil
import subprocess
import sys
import time
import xml.etree.ElementTree as ET

ROOT = Path(os.environ.get('CHIMAERA_REPO_ROOT', str(Path(__file__).resolve().parents[1])))
IMAGE = 'ghcr.io/librelane/librelane@sha256:d109140b8f17fc54f4fca998beb8124f4949404ec52e339eebd2250854a18b5a'
CORNERS = ('nom_fast_1p32V_m40C', 'nom_slow_1p08V_125C', 'nom_typ_1p20V_25C')


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('grt', type=Path)
    parser.add_argument('job', type=Path)
    parser.add_argument('--tag', default='cmos5l-fanout-clone-hold-20261020')
    parser.add_argument('--worker', action='store_true')
    args = parser.parse_args()
    grt, job = args.grt.resolve(), args.job.resolve()
    if not grt.is_relative_to(ROOT / '.local-cmos5l') or not job.is_relative_to(ROOT / '.local-cmos5l'):
        parser.error('GRT and job must be under .local-cmos5l')
    if not args.tag.replace('-', '').isalnum():
        parser.error('tag must be alphanumeric with hyphens')
    extracted = ROOT / 'runs' / (args.tag + '-extracted')
    signoff = ROOT / 'runs' / (args.tag + '-signoff')
    if not args.worker:
        if extracted.exists() or signoff.exists():
            parser.error('refusing to reuse a physical run directory')
        job.mkdir(parents=True, exist_ok=False)
        snapshot = job / 'executed-continuation.py'
        snapshot.write_bytes(Path(__file__).read_bytes())
        compile(snapshot.read_text(), str(snapshot), 'exec')
        child_env = os.environ.copy()
        child_env['CHIMAERA_REPO_ROOT'] = str(ROOT)
        with (job / 'launcher.log').open('x') as log:
            child = subprocess.Popen(['rtk', 'proxy', sys.executable, str(snapshot), str(grt), str(job), '--tag', args.tag, '--worker'],
                cwd=ROOT, env=child_env, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
        print(json.dumps(dict(pid=child.pid, job=str(job))))
        return 0
    status = dict(image=IMAGE, grt=str(grt), extracted=str(extracted), signoff=str(signoff), submission_package_unchanged=True)

    def record(stage, **values):
        status.update(stage=stage, at=datetime.datetime.now().astimezone().isoformat(), **values)
        temporary = job / 'STATUS.tmp'
        temporary.write_text(json.dumps(status, indent=2) + '\n')
        temporary.replace(job / 'STATUS.json')

    def require(condition, message):
        if not condition:
            raise RuntimeError(message)

    env = os.environ.copy()
    env.update(PDK_ROOT=str(ROOT / '.local-cmos5l/pdk'), PDK='ihp-sg13cmos5l', LIBRELANE_IMAGE_OVERRIDE=IMAGE,
        MPLCONFIGDIR=str(ROOT / '.local-cmos5l/mpl'), PYTHONDONTWRITEBYTECODE='1')
    env['PATH'] = str(Path(sys.executable).parent) + ':' + env['PATH']

    def command(args, log):
        with (job / log).open('x') as stream:
            result = subprocess.run(args, cwd=ROOT, env=env, stdout=stream, stderr=subprocess.STDOUT)
        require(result.returncode == 0, f'{log} exited {result.returncode}')

    def flow(destination, initial, begin, log, end=None):
        require(not destination.exists(), f'refusing to overwrite {destination}')
        # The pinned CLI validates --force-run-dir as an existing directory.
        # Allocate it exclusively here; never reuse an earlier physical run.
        destination.mkdir(parents=True, exist_ok=False)
        args = ['rtk', 'proxy', sys.executable, '-u', '-m', 'librelane', '--pdk-root', env['PDK_ROOT'],
            '--docker-no-tty', '--dockerized', '--pdk-root', env['PDK_ROOT'], '--pdk', 'ihp-sg13cmos5l', '--manual-pdk',
            '--design-dir', str(ROOT / 'src'), '--with-initial-state', str(initial), '--from', begin,
            '--run-tag', destination.name, '--force-run-dir', str(destination)]
        if end:
            args += ['--to', end]
        args += [str(grt / 'resolved.json')]
        (job / (log + '.command.json')).write_text(json.dumps(args, indent=2) + '\n')
        command(args, log)

    try:
        record('WAITING_FOR_BOUNDED_GRT_SCREEN')
        deadline = time.monotonic() + 660
        while True:
            require(time.monotonic() < deadline, 'GRT screen did not complete within wait bound')
            try:
                stage = json.loads((grt / 'STATUS.json').read_text())['stage']
            except (OSError, ValueError, KeyError):
                stage = 'PENDING'
            if stage in ('DIAGNOSTIC_ERROR', 'STOPPED_AT_TIME_BOUND'):
                raise RuntimeError(f'GRT screen stopped: {stage}')
            if stage == 'CHECKS_COMPLETED':
                break
            time.sleep(5)
        result = json.loads((grt / 'SCREEN-RESULT.json').read_text())
        route_log = (grt / '01-global-routing/openroad-globalrouting.log').read_text()
        require('[ERROR' not in route_log, 'routing log contains a tool error')
        overflows = re.findall(r'^Total\s+\d+\s+\d+\s+[\d.]+%\s+\d+\s*/\s*\d+\s*/\s*(\d+)\s*$', route_log, re.M)
        require(bool(overflows) and int(overflows[-1]) == 0, 'final measured GRT overflow is not zero')
        for corner in result['corners'].values():
            require(corner['timing__setup__ws'] >= 0 and corner['timing__hold__ws'] >= 0, 'GRT timing slack fails')
            require(all(value == 0 for key,value in corner.items() if key.endswith(('__count', '__tns'))), 'GRT violation count/TNS fails')
        invariants = grt / ('ECO-INVARIANTS.json' if result['boundary'] == 'POST_GRT_ANTENNA_REPAIR_ESTIMATES_NOT_SIGNOFF' else 'GRT-INVARIANTS.json')
        require(json.loads(invariants.read_text())['result'] == 'PASS', 'checkpoint invariants failed')
        for key in ('antenna__violating__nets', 'antenna__violating__pins'):
            require(result['antenna'].get(key) == 0, f'fresh antenna gate {key} fails')
        state = Path(result['state'])
        initial_odb = Path(json.loads(state.read_text())['odb'])
        require(sha(initial_odb) == result['odb_sha256'], 'GRT ODB changed after screening')
        if invariants.name == 'ECO-INVARIANTS.json':
            proof = json.loads(invariants.read_text())
            require(proof['output_odb_sha256'] == result['odb_sha256'] and
                proof['input_odb_sha256'] == result['input_odb_sha256'], 'ECO invariants belong to different checkpoints')
        config = json.loads((grt / 'resolved.json').read_text())
        require(config['CLOCK_PERIOD'] == 20 and config['DIE_AREA'] == [0, 0, 1289.28, 710.64], 'clock/die changed')
        require(config['GRT_ALLOW_CONGESTION'] is False, 'congestion gate relaxed')
        require(config['RUN_FILL_INSERTION'] is True, 'physical fillers must be restored after routing')
        require(importlib.metadata.version('librelane') == '3.1.0.dev3', 'host LibreLane version differs')
        (job / 'INPUTS.json').write_text(json.dumps(dict(grt_result_sha256=sha(grt / 'SCREEN-RESULT.json'), config_sha256=sha(grt / 'resolved.json'),
            odb_sha256=sha(initial_odb), image=IMAGE, source_lineage='Checkpoint ECO; no clean source-commit claim'), indent=2) + '\n')
        record('DETAILED_ROUTING_AND_FRESH_EXTRACTION')
        flow(extracted, state, 'OpenROAD.DetailedRouting', 'extraction.log', 'OpenROAD.STAPostPNR')
        metrics = json.loads((extracted / 'final/metrics.json').read_text())
        for corner in CORNERS:
            for kind in ('setup', 'hold'):
                require(metrics[f'timing__{kind}__ws__corner:{corner}'] >= 0, f'extracted {corner} {kind} slack fails')
                for key in (f'timing__{kind}_vio__count', f'timing__{kind}__tns'):
                    require(metrics[f'{key}__corner:{corner}'] == 0, f'extracted {corner} {key} fails')
            for kind in ('slew', 'cap', 'fanout'):
                require(metrics[f'design__max_{kind}_violation__count__corner:{corner}'] == 0, f'extracted {corner} {kind} fails')
        for key in ('route__drc_errors', 'antenna__violating__nets', 'antenna__violating__pins', 'design__critical_disconnected_pin__count'):
            require(metrics[key] == 0, f'extracted physical gate {key} fails')
        record('PHYSICAL_SIGNOFF')
        states = list(extracted.glob('*-openroad-stapostpnr/state_out.json'))
        require(len(states) == 1, 'missing unique extracted STA state')
        flow(signoff, states[0], 'OpenROAD.IRDropReport', 'signoff.log')
        record('GRID_AND_PHYSICAL_AUDIT')
        probe = job / 'grid-probe.json'
        command(['rtk','proxy',sys.executable,str(ROOT / 'scripts/probe-physical-signoff.py'),str(signoff),str(probe)], 'grid-probe.log')
        command(['rtk','proxy',sys.executable,str(ROOT / 'scripts/audit-physical-signoff.py'),str(signoff),'--grid-probe',str(probe),'--route-run',str(extracted)], 'physical-audit.log')
        record('TINY_TAPEOUT_PRECHECK')
        command(['rtk','proxy',sys.executable,str(ROOT / '.local-cmos5l/run-isolated-precheck-20261017.py'),signoff.name], 'precheck-launch.log')
        record('GATE_SIMULATION')
        (job / 'src').symlink_to(ROOT / 'src', target_is_directory=True)
        (job / 'scripts').symlink_to(ROOT / 'scripts', target_is_directory=True)
        shutil.copytree(ROOT / 'test', job / 'test', ignore=shutil.ignore_patterns('sim_build','__pycache__','results.xml','*.fst','*.vcd','gate_level_netlist.v'))
        shutil.copyfile(signoff / 'final/nl/tt_um_chimaera.nl.v', job / 'test/gate_level_netlist.v')
        env['PATH'] = str(ROOT / '.local-cmos5l/custom-gds-test-venv/bin') + ':' + env['PATH']
        command(['rtk','proxy','make','-C',str(job / 'test'),'GATES=yes'], 'gate-simulation.log')
        xml = ET.parse(job / 'test/results.xml')
        require(len(xml.findall('.//testcase')) == 6 and not xml.findall('.//failure') and not xml.findall('.//error'), 'gate tests did not all pass')
        (signoff / 'COMPLETION.json').write_text(json.dumps(dict(flow_exit_code=0,precheck_exit_code=0,precheck_ran=True,gate_simulation_exit_code=0),indent=2)+'\n')
        record('LOCAL_CANDIDATE_VERIFIED_PACKAGE_PROMOTION_PENDING', gds_sha256=sha(signoff / 'final/gds/tt_um_chimaera.gds'))
        return 0
    except Exception as error:
        record('STOPPED_AT_FAILED_GATE', reason=str(error))
        print(str(error), flush=True)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
