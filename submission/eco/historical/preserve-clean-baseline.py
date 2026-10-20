"""Archive completed routed views and evidence without changing the source run."""
import datetime
import hashlib
import json
from pathlib import Path
import subprocess
import tarfile

ROOT = Path('/home/aarushlenka/GitRepos/Chimaera')
RUN = ROOT / 'runs/cmos5l-single-wire-20261016'
OUT = ROOT / '.local-cmos5l/preserved-20261017-single-wire'
OUT.mkdir(exist_ok=False)

def capture(name, args):
    result = subprocess.run(['rtk', 'proxy', *args], cwd=ROOT, capture_output=True)
    (OUT / name).write_bytes(result.stdout + result.stderr)
    if result.returncode:
        raise RuntimeError(f'{name}: exit {result.returncode}')

capture('git-head.txt', ['git', 'rev-parse', 'HEAD'])
capture('git-status.txt', ['git', 'status', '--short', '--branch'])
capture('worktree.patch', ['git', 'diff', '--binary'])
capture('support-tools-head.txt', ['git', '-C', 'tt', 'rev-parse', 'HEAD'])
capture('image.json', ['docker', 'image', 'inspect', 'ghcr.io/librelane/librelane:3.1.0.dev3'])
capture('container-tool-versions.txt', ['docker', 'run', '--rm', '--user', '1000:1000',
    'ghcr.io/librelane/librelane:3.1.0.dev3', 'python3', '-c',
    'import subprocess,importlib.metadata as m; print("LibreLane",m.version("librelane")); '
    '[subprocess.run(x) for x in [["openroad","-version"],["klayout","-v"],["magic","--version"]]]'])
capture('host-packages.txt', [str(ROOT / '.local-cmos5l/venv311/bin/python'), '-m', 'pip', 'freeze'])

selected = set()
for path in RUN.rglob('*'):
    if not path.is_file():
        continue
    rel = path.relative_to(RUN)
    # Full final views, all extracted STA and signoff evidence, and replay metadata.
    if rel.parts[0] == 'final' or (rel.parts[0][:2].isdigit() and int(rel.parts[0][:2]) >= 11) or len(rel.parts) == 1 or path.suffix in {'.json', '.tcl'} or path.name == 'COMMANDS':
        selected.add(path)
for rel in ['src/config.json', 'src/user_config.json', 'info.yaml',
            '.local-cmos5l/cmos5l-single-wire-20261016.json',
            '.local-cmos5l/cmos5l-single-wire-20261016.log',
            '.local-cmos5l/cmos5l-single-wire-20261016.exit',
            '.local-cmos5l/cmos5l-single-wire-20261016.finished-at',
            '.local-cmos5l/run-targeted-ripup.sh', '.local-cmos5l/launch-targeted-ripup.py',
            'scripts/local-harden.sh', 'scripts/install-cmos5l-pdk.sh', 'flow.md', 'decisions.md']:
    selected.add(ROOT / rel)
selected.update((ROOT / 'src').glob('*.v'))
pdk = ROOT / '.local-cmos5l/pdk/ihp-sg13cmos5l'
selected.add(pdk / 'SOURCES')
# Include the exact models, extraction rules, LEFs and signoff technology files.
for base in [pdk / 'libs.tech', pdk / 'libs.ref/sg13cmos5l_stdcell', pdk / 'libs.ref/sg13cmos5l_io']:
    selected.update(p for p in base.rglob('*') if p.is_file())

records = []
for path in sorted(selected):
    with path.open('rb') as stream:
        digest = hashlib.file_digest(stream, 'sha256').hexdigest()
    records.append({'path': str(path.relative_to(ROOT)), 'size': path.stat().st_size, 'sha256': digest})
manifest = {'created_at': datetime.datetime.now().astimezone().isoformat(),
            'source_run': str(RUN.relative_to(ROOT)),
            'meaning': 'Physical-clean baseline; setup/hold/slew/cap FAIL; precheck unestablished',
            'files': records}
(OUT / 'MANIFEST.json').write_text(json.dumps(manifest, indent=2) + '\n')
(OUT / 'SHA256SUMS').write_text(''.join(f"{r['sha256']}  {r['path']}\n" for r in records))
archive = OUT / 'routed-baseline.tar.gz'
with tarfile.open(archive, 'w:gz', compresslevel=2, dereference=True) as tar:
    for path in sorted(selected):
        tar.add(path, arcname=str(path.relative_to(ROOT)), recursive=False)
with archive.open('rb') as stream:
    digest = hashlib.file_digest(stream, 'sha256').hexdigest()
(OUT / 'ARCHIVE.sha256').write_text(f'{digest}  {archive.name}\n')
# Read every archived byte and compare against source manifest (not merely tar listing).
expected = {r['path']: r for r in records}
with tarfile.open(archive, 'r:gz') as tar:
    for member in tar:
        with tar.extractfile(member) as stream:
            assert hashlib.file_digest(stream, 'sha256').hexdigest() == expected.pop(member.name)['sha256']
assert not expected
(OUT / 'RESTORE.md').write_text('''# Restore routed baseline

This archive preserves final ODB, netlists, DEF, SDC, nominal SPEF, GDS,
all-corner extracted reports, physical signoff reports, actual resolved config,
RTL snapshot, dirty-tree patch, PDK models/rules and runtime tool identities.
Intermediate detailed-router snapshots remain untouched in the original run.

Verify: from this directory run `rtk proxy sha256sum -c ARCHIVE.sha256`.
Restore into a NEW EMPTY directory using
`rtk proxy tar -xzf /absolute/path/to/routed-baseline.tar.gz -C /new/empty/directory`.
From that directory verify `rtk proxy sha256sum -c /absolute/path/to/SHA256SUMS`.
Do not extract over the working repository or apply worktree.patch automatically.
JSON state files contain original absolute paths: copy and explicitly remap them
when replaying in a different directory. Keep the original state files as evidence.
Use the image digest in image.json and the archived PDK SOURCES/models/rules;
tool versions are measured in container-tool-versions.txt.

Baseline is NOT signoff: slow setup, fast hold and electrical checks fail.
The experimental Metal2 40% reservation is retained in resolved.json;
production src/config.json has not been replaced by that experiment.
''')
(OUT / 'VERIFIED.json').write_text(json.dumps({'archive_sha256': digest,
    'verified_files': len(records), 'verified_at': datetime.datetime.now().astimezone().isoformat()}, indent=2) + '\n')
print(json.dumps({'archive': str(archive), 'sha256': digest, 'files': len(records)}, indent=2), flush=True)
