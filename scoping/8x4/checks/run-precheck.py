#!/usr/bin/env python3
"""Run the unchanged pinned Tiny Tapeout precheck on an exact GDS file.

Same steps as .local-cmos5l/run-isolated-precheck-20261017.py, but the GDS path
and the isolated work directory are arguments, so an 8x4 build outside runs/
can be checked. Read-only with respect to the run except for the new work dir.
"""
import argparse
import datetime
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
IMAGE = 'ghcr.io/librelane/librelane@sha256:d109140b8f17fc54f4fca998beb8124f4949404ec52e339eebd2250854a18b5a'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('gds', type=Path)
    parser.add_argument('work', type=Path)
    args = parser.parse_args()
    gds, work = args.gds.resolve(), args.work.resolve()
    if not gds.is_file() or gds.stat().st_size == 0:
        raise SystemExit(f'no usable GDS at {gds}')
    if work.exists():
        raise SystemExit(f'refusing to reuse {work}')
    work.mkdir(parents=True)
    shutil.copytree(ROOT / 'tt/precheck', work / 'precheck',
                    ignore=shutil.ignore_patterns('__pycache__', 'reports'))
    (work / 'precheck/reports').mkdir()
    (work / 'tech').symlink_to(ROOT / 'tt/tech', target_is_directory=True)
    (work / 'bin').mkdir()
    wrapper = work / 'bin/klayout'
    wrapper.write_text(f'''#!/usr/bin/env bash
set -euo pipefail
docker run --rm --user 1000:1000 \\
  -e QT_QPA_PLATFORM=offscreen \\
  -e PDK_ROOT={ROOT}/.local-cmos5l/pdk \\
  -e PDK=ihp-sg13cmos5l \\
  -v {ROOT}:{ROOT} \\
  -w "$PWD" {IMAGE} \\
  klayout "$@"
''')
    wrapper.chmod(0o755)
    with gds.open('rb') as stream:
        gds_hash = hashlib.file_digest(stream, 'sha256').hexdigest()
    provenance = {'started_at': datetime.datetime.now().astimezone().isoformat(),
        'gds': str(gds), 'gds_sha256': gds_hash,
        'support_tools_commit': subprocess.check_output(['git', '-C', str(ROOT / 'tt'), 'rev-parse', 'HEAD'], text=True).strip(),
        'python': sys.version,
        'packages': {p: importlib.metadata.version(p) for p in ['gdstk', 'klayout', 'PyYAML']},
        'drc_binary': f'Pinned LibreLane image KLayout 0.30.9; Python layout API uses archived host package versions',
        'script_hashes': {str(p.relative_to(work)): hashlib.sha256(p.read_bytes()).hexdigest()
                          for p in (work / 'precheck').rglob('*') if p.is_file()}}
    (work / 'PROVENANCE.json').write_text(json.dumps(provenance, indent=2) + '\n')
    env = os.environ.copy()
    env['PATH'] = str(work / 'bin') + ':' + env['PATH']
    env['PDK_ROOT'] = str(ROOT / '.local-cmos5l/pdk')
    env['PDK'] = 'ihp-sg13cmos5l'
    with (work / 'precheck.log').open('x') as log:
        result = subprocess.run([str(ROOT / '.local-cmos5l/venv311/bin/python'),
            str(work / 'precheck/precheck.py'), '--gds', str(gds), '--tech', 'ihp-sg13cmos5l'],
            cwd=work / 'precheck', env=env, stdout=log, stderr=subprocess.STDOUT)
    provenance['finished_at'] = datetime.datetime.now().astimezone().isoformat()
    provenance['exit_code'] = result.returncode
    (work / 'PROVENANCE.json').write_text(json.dumps(provenance, indent=2) + '\n')
    print(json.dumps({'precheck_exit_code': result.returncode,
                      'reports': str(work / 'precheck/reports')}, indent=2))
    return result.returncode


if __name__ == '__main__':
    raise SystemExit(main())
