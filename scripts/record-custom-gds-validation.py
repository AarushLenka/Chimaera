#!/usr/bin/env python3
"""Collect hash-bound local validation evidence without changing design bytes."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def passed_xml(path):
    tree = ET.parse(path)
    return bool(tree.findall('.//testcase')) and not any(tree.findall('.//' + tag) for tag in ('failure', 'error', 'skipped'))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('work', type=Path)
    parser.add_argument('--gate-log', default='gate-simulation-final.log')
    args = parser.parse_args()
    work = args.work.resolve()
    package = ROOT / 'submission'
    path = package / 'MANIFEST.json'
    manifest = json.loads(path.read_text())

    def copy(source, relative):
        dest = package / relative
        dest.parent.mkdir(parents=True, exist_ok=True)
        if dest.exists() and sha(dest) != sha(source):
            raise ValueError(f'refusing to overwrite different evidence: {dest}')
        shutil.copyfile(source, dest)
        manifest['files'][relative] = dict(sha256=sha(dest), bytes=dest.stat().st_size)
        manifest['sources'][relative] = dict(source=str(source.relative_to(ROOT)), source_sha256=sha(source))

    archive = json.loads((ROOT / '.local-cmos5l/preserved-20261020-residual-sizing/passing-result.tar.gz.manifest.json').read_text())
    run = ROOT / manifest['build_run']
    for relative in ('odb/tt_um_chimaera.odb', 'spef/nom/tt_um_chimaera.nom.spef'):
        source = run / 'final' / relative
        expected = archive['files'][str(source.relative_to(ROOT))]['sha256']
        if sha(source) != expected:
            raise ValueError(f'extracted view differs from preservation archive: {source}')
        name = 'evidence/extracted/' + source.name + '.gz'
        dest = package / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        if not dest.exists():
            with source.open('rb') as inp, dest.open('xb') as raw:
                with gzip.GzipFile(filename='', mode='wb', fileobj=raw, mtime=0) as encoded:
                    shutil.copyfileobj(inp, encoded)
        with gzip.open(dest, 'rb') as decoded:
            if hashlib.file_digest(decoded, 'sha256').hexdigest() != expected:
                raise ValueError(f'compressed physical evidence differs: {dest}')
        manifest['files'][name] = dict(sha256=sha(dest), bytes=dest.stat().st_size)
        manifest['sources'][name] = dict(source=str(source.relative_to(ROOT)), source_sha256=expected, compression='gzip')
    for name, expected in archive['files'].items():
        if (name.startswith('src/') and name.count('/') == 1) or name == 'info.yaml':
            source = ROOT / name
            if sha(source) != expected['sha256']:
                raise ValueError(f'original build input changed: {name}')
            copy(source, 'evidence/source/' + name)
    if sha(work / 'test/gate_level_netlist.v') != manifest['files']['nl/tt_um_chimaera.nl.v']['sha256']:
        raise ValueError('gate-level test did not use the packaged netlist')
    gl_xml, gl_log = work / 'test/results.xml', work / args.gate_log
    if passed_xml(gl_xml) and 'TESTS=6 PASS=6 FAIL=0 SKIP=0' in gl_log.read_text():
        copy(gl_xml, 'evidence/package-gate-simulation/results.xml')
        copy(gl_log, 'evidence/package-gate-simulation/simulation.log')
        for name in ('Makefile', 'test.py', 'tb.v', 'requirements.txt'):
            copy(work / 'test' / name, 'evidence/package-gate-simulation/test/' + name)
        copy(ROOT / 'scripts/prepare-ihp-functional-model.py', 'evidence/package-gate-simulation/prepare-ihp-functional-model.py')
        for name in ('sg13cmos5l_functional.v', 'sg13cmos5l_functional.provenance.json'):
            copy(work / 'test/sim_build/gl' / name, 'evidence/package-gate-simulation/' + name)
        manifest['status']['package_gate_simulation'] = 'PASS_6_OF_6_ZERO_DELAY'
    status = json.loads((work / 'STATUS.json').read_text())
    if status.get('stage') == 'COMPLETED' and status.get('precheck_exit_code') == 0:
        gds = work / 'tt_submission/tt_um_chimaera.gds'
        lef = work / 'tt_submission/tt_um_chimaera.lef'
        if sha(gds) != manifest['gds_sha256'] or sha(lef) != manifest['files']['lef/tt_um_chimaera.lef']['sha256']:
            raise ValueError('fresh precheck input differs from package')
        if not passed_xml(work / 'precheck/reports/results.xml'):
            raise ValueError('precheck XML did not pass')
        for source in sorted((work / 'precheck/reports').iterdir()):
            if source.is_file():
                copy(source, 'evidence/package-precheck/reports/' + source.name)
        copy(work / 'precheck.log', 'evidence/package-precheck/precheck.log')
        copy(work / 'STATUS.json', 'evidence/package-precheck/STATUS.json')
        manifest['status']['package_precheck'] = 'PASS'
    manifest['tools'].update(yosys='0.66', yosys_commit='86f2ddebce7e98ce7cacc27e8a5c14cb53b51b51', netgen='1.5.320')
    environment = json.loads(subprocess.check_output([str(ROOT / '.local-cmos5l/custom-gds-test-venv/bin/python'), '-c',
        'import sys,cocotb,subprocess,json; print(json.dumps(dict(python=sys.version,cocotb=cocotb.__version__,iverilog=subprocess.check_output(["iverilog","-V"],text=True,stderr=subprocess.DEVNULL).splitlines()[0])))'], text=True))
    summary = dict(gds_sha256=manifest['gds_sha256'],
        lef_sha256=manifest['files']['lef/tt_um_chimaera.lef']['sha256'],
        functional_netlist_sha256=manifest['files']['nl/tt_um_chimaera.nl.v']['sha256'],
        zero_delay_gate_simulation=manifest['status']['package_gate_simulation'],
        fresh_package_precheck=manifest['status']['package_precheck'],
        test_environment=environment,
        note='Initial dependency/model failures are retained in the local work directory; final gate evidence uses the recorded functional-model adaptation. Fanout is unresolved.')
    summary_path = package / 'evidence/LOCAL-VALIDATION.json'
    summary_path.write_text(json.dumps(summary, indent=2) + '\n')
    manifest['files']['evidence/LOCAL-VALIDATION.json'] = dict(sha256=sha(summary_path), bytes=summary_path.stat().st_size)
    path.write_text(json.dumps(manifest, indent=2) + '\n')
    print(json.dumps(manifest['status'], indent=2))


if __name__ == '__main__':
    main()
