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
CASES = ['reconfigure', 'scan', 'pixel', 'uart', 'identity', 'guard', 'fault']


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def sources(gates, work):
    if not gates:
        return sorted((ROOT / 'src').glob('*.v'))
    package = ROOT / 'submission'
    manifest = json.loads((package / 'MANIFEST.json').read_text())
    name = 'nl/tt_um_chimaera.nl.v'
    nl = package / name
    if digest(nl) != manifest['files'][name]['sha256']:
        raise SystemExit('Gate netlist differs from the sealed manifest')
    pdk = Path(os.environ['PDK_ROOT']).resolve() / manifest['pdk']
    if (pdk / 'SOURCES').read_bytes() != (package / 'evidence/PDK-SOURCES.txt').read_bytes():
        raise SystemExit('The PDK marker differs from g7b')
    std = pdk / 'libs.ref/sg13cmos5l_stdcell/verilog'
    functional = work / 'functional.v'
    subprocess.run([sys.executable, ROOT / 'scripts/prepare-ihp-functional-model.py',
                    std / 'sg13cmos5l_stdcell.v', functional], check=True)
    return ['-DGL_TEST','-DFUNCTIONAL','-DSIM',
            pdk / 'libs.ref/sg13cmos5l_io/verilog/sg13cmos5l_io.v',
            std / 'sg13cmos5l_udp.v', functional, nl]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--gates', action='store_true', help='use the g7b netlist and PDK_ROOT')
    parser.add_argument('--jobs', type=int, default=2, choices=range(1, 9))
    parser.add_argument('--out', type=Path, help='new directory for raw samples and XML')
    parser.add_argument('--case', action='append', choices=CASES)
    args = parser.parse_args()
    names = args.case or CASES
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
                    *sources(args.gates, work), BENCH/'pins_tb.v'], check=True)
    env = dict(os.environ, CHIMAERA_WORK=str(work), CHIMAERA_SIM=str(sim),
               PYTHONDONTWRITEBYTECODE='1', PYTEST_DISABLE_PLUGIN_AUTOLOAD='1')

    def test(name):
        xml = work / (name + '.xml')
        node = f'test/pins/test_loaded.py::test_{name}'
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
