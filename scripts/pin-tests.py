#!/usr/bin/env python3
"""Build one Icarus image and run each independent pin experiment in isolation."""
import argparse
import concurrent.futures
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
BENCH = ROOT / 'test/pins'
CASES = ['reconfigure', 'scan', 'pixel', 'uart', 'identity', 'guard', 'fault', 'sweep', 'spacing', 'width']
FIRMWARE = ["sensor", "start", "stuck", "aborts", "gaps"]
SWEEPS = ["sensor_all", "address_all", "uart_all", "identity_all"]
SERIAL = ["bridge", "intervene", "overlap"]
LAB = ["keyboard", "jitter"]
CASES += FIRMWARE + SERIAL + LAB
GROUPS = {
    "serial": ["bridge", "intervene", "overlap"],
    "lab": LAB,
    "controls": ["sensor", "start", "stuck", "aborts", "gaps", "spacing", "width"],
    "loaded": ["reconfigure", "scan", "pixel", "uart", "identity", "guard", "fault", "sweep"],
}
if sorted(sum(GROUPS.values(), [])) != sorted(CASES):
    raise RuntimeError("each paired case must belong to one CI group")
MODELS = {
    'stdcell/verilog/sg13cmos5l_stdcell.v': 'b0adbc84c8f78feb01c3d8d9d55e9818ee6502347d336f3a1f846e6a5d64e0a2',
    'stdcell/verilog/sg13cmos5l_udp.v': '5491a3edf7468792b5222e7abe057e0583a407c01b2086d4fd44a55b6cf88055',
    'io/verilog/sg13cmos5l_io.v': '204e15c480c16215bbf3eec9edba94104924a28fb81075ed63041f907c514ff9',
}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_models(package, pdk, fetch):
    marker = (package / 'evidence/PDK-SOURCES.txt').read_bytes()
    revision = marker.decode().split()[1]
    if fetch:
        pdk.mkdir(parents=True)  # refuse an existing installation
    elif (pdk / 'SOURCES').read_bytes() != marker:
        raise SystemExit('The PDK marker differs from g7b')
    for model, expected in MODELS.items():
        path = pdk / ('libs.ref/sg13cmos5l_' + model)
        if fetch:
            path.parent.mkdir(parents=True, exist_ok=True)
            url = (f'https://raw.githubusercontent.com/IHP-GmbH/IHP-Open-PDK/{revision}/'
                   f'{path.relative_to(pdk.parent)}')
            subprocess.run(['curl', '-fsSL', '--retry', '3', '-o', path, url], check=True)
        if digest(path) != expected:
            raise SystemExit(f'IHP model checksum mismatch for {path}')
    if fetch:
        (pdk / 'SOURCES').write_bytes(marker)


def sources(gates, work, fetch):
    if not gates:
        return sorted((ROOT / 'src').glob('*.v'))
    package = ROOT / 'submission'
    manifest = json.loads((package / 'MANIFEST.json').read_text())
    name = 'nl/tt_um_chimaera.nl.v'
    nl = package / name
    if digest(nl) != manifest['files'][name]['sha256']:
        raise SystemExit('Gate netlist differs from the sealed manifest')
    pdk = Path(os.environ['PDK_ROOT']).resolve() / manifest['pdk']
    check_models(package, pdk, fetch)
    std = pdk / 'libs.ref/sg13cmos5l_stdcell/verilog'
    functional = work / 'functional.v'
    subprocess.run([sys.executable, ROOT / 'scripts/prepare-ihp-functional-model.py',
                    std / 'sg13cmos5l_stdcell.v', functional], check=True)
    return ['-DGL_TEST','-DFUNCTIONAL','-DSIM',
            pdk / 'libs.ref/sg13cmos5l_io/verilog/sg13cmos5l_io.v',
            std / 'sg13cmos5l_udp.v', functional, nl]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--rtl-sweeps', action='store_true', help='run the exhaustive RTL controls')
    parser.add_argument('--gates', action='store_true', help='use the g7b netlist and PDK_ROOT')
    parser.add_argument('--fetch-models', action='store_true',
                        help='download only three verified simulation files into a fresh PDK_ROOT')
    parser.add_argument('--jobs', type=int, default=2, choices=range(1, 9))
    parser.add_argument('--out', type=Path, help='new directory for raw samples and XML')
    parser.add_argument('--group', choices=GROUPS)
    parser.add_argument('--case', action='append', choices=CASES + SWEEPS)
    args = parser.parse_args()
    if args.fetch_models and not args.gates:
        parser.error('--fetch-models requires --gates')
    if args.gates and not os.environ.get('PDK_ROOT'):
        parser.error('set PDK_ROOT for --gates')
    if not __debug__ or os.environ.get('PYTHONOPTIMIZE'):
        parser.error('run with assertions enabled')
    if args.group and (args.case or args.rtl_sweeps):
        parser.error('--group cannot be combined with --case or --rtl-sweeps')
    if args.rtl_sweeps and (args.gates or args.case):
        parser.error('--rtl-sweeps is a standalone RTL suite')
    names = args.case or (SWEEPS if args.rtl_sweeps else GROUPS.get(args.group, CASES))
    if len(set(names)) != len(names):
        parser.error('each case may be selected once')
    if args.out:
        work = args.out.resolve()
        work.mkdir(parents=True)
    else:
        work = Path(tempfile.mkdtemp(prefix='chimaera-pins-'))
    print('Raw samples and XML in', work, flush=True)
    sim = work / 'pins.vvp'
    subprocess.run(['iverilog', '-g2012', '-s', 'pins_tb', '-o', sim,
                    *sources(args.gates, work, args.fetch_models), BENCH/'pins_tb.v'], check=True)
    env = dict(os.environ, CHIMAERA_WORK=str(work), CHIMAERA_SIM=str(sim), CHIMAERA_GATES=str(int(args.gates)),
               PYTHONDONTWRITEBYTECODE='1', PYTEST_DISABLE_PLUGIN_AUTOLOAD='1')

    def test(name):
        xml = work / (name + '.xml')
        module = "firmware" if name in FIRMWARE + SWEEPS else "loaded"
        if name in LAB:
            module = "lab"
        if name in SERIAL:
            module = "bridge"
        node = f'test/pins/{module}.py::test_{name}'
        result = subprocess.run([sys.executable, '-m', 'pytest', '-p', 'no:cacheprovider',
                                 '-q', '-s', node, '--junitxml', xml], env=env, cwd=ROOT,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        print(result.stdout, flush=True)
        suite = ET.parse(xml)
        cases = suite.findall('.//testcase')
        if (result.returncode or len(cases) != 1 or cases[0].get('name') != 'test_' + name
                or any(suite.findall('.//' + tag) for tag in ('error', 'failure', 'skipped'))):
            raise RuntimeError(f'{name} did not pass cleanly')
        return json.loads((work / ('test_' + name) / 'report.json').read_text())

    with concurrent.futures.ThreadPoolExecutor(max_workers=args.jobs) as pool:
        reports = dict(zip(names, pool.map(test, names)))
    (work / 'results.json').write_text(json.dumps(reports, indent=2, sort_keys=True) + '\n')
    print('PASS', len(reports), 'gate' if args.gates else 'RTL', 'pin tests')


if __name__ == '__main__':
    main()
