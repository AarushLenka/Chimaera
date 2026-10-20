"""Preserve the completed October 18/19 physical result without mutating it.

The output is intentionally a new archive directory.  It contains the actual
final extracted implementation, the downstream evidence, the preparation and
checkpoint lineage, and enough matched PDK/tool metadata to restore the trial
into a different empty directory.  It does not replace the earlier baseline
archive and aborts if its output directory already exists.
"""

from __future__ import annotations

import datetime
import hashlib
import importlib.metadata
import json
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path


ROOT = Path("/home/aarushlenka/GitRepos/Chimaera")
RUN = ROOT / "runs/cmos5l-load-isolation-grt-to-drt-20261018"
OUT = ROOT / ".local-cmos5l/preserved-20261019-grt-to-drt"
PARENT_RUNS = (
    ROOT / "runs/cmos5l-load-isolation-signal-reroute-20261017",
    ROOT / "runs/cmos5l-load-isolation-neighbours-20261017",
    ROOT / "runs/cmos5l-load-isolation-decap-slots-20261017",
)


def digest(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def rel(path: Path) -> str:
    return str(path.relative_to(ROOT))


def capture(path: Path, argv: list[str]) -> None:
    result = subprocess.run(argv, cwd=ROOT, capture_output=True)
    path.write_bytes(result.stdout + result.stderr)
    if result.returncode:
        raise RuntimeError(f"{argv!r}: exit {result.returncode}")


def _package_exists(name: str) -> bool:
    try:
        importlib.metadata.version(name)
    except importlib.metadata.PackageNotFoundError:
        return False
    return True


if not RUN.is_dir():
    raise SystemExit(f"missing completed run: {RUN}")
if OUT.exists():
    raise SystemExit(f"refusing to overwrite existing preservation directory: {OUT}")
required = (
    RUN / "COMPLETION.json",
    RUN / "resolved.json",
    RUN / "TRIAL-MANIFEST.json",
    RUN / "final/metrics.json",
    RUN / "final/odb/tt_um_chimaera.odb",
    RUN / "final/def/tt_um_chimaera.def",
    RUN / "final/nl/tt_um_chimaera.nl.v",
    RUN / "final/pnl/tt_um_chimaera.pnl.v",
    RUN / "final/sdc/tt_um_chimaera.sdc",
    RUN / "final/spef/nom/tt_um_chimaera.nom.spef",
    RUN / "final/gds/tt_um_chimaera.gds",
    RUN / "precheck-work/PROVENANCE.json",
    RUN / "precheck-work/precheck/reports/results.md",
)
missing = [str(path) for path in required if not path.is_file()]
if missing:
    raise SystemExit("missing required evidence:\n" + "\n".join(missing))

free_before = shutil.disk_usage(ROOT).free
source_bytes = sum(path.stat().st_size for path in RUN.rglob("*") if path.is_file())
if free_before < source_bytes + 2 * 1024**3:
    raise SystemExit(
        f"insufficient free space: {free_before} bytes before archive, "
        f"{source_bytes} bytes in source run"
    )

OUT.mkdir()
(OUT / "archive-inputs").mkdir()

# Record the exact working-tree state without staging or changing it.
capture(OUT / "archive-inputs/git-head.txt", ["git", "rev-parse", "HEAD"])
capture(OUT / "archive-inputs/git-status.txt", ["git", "status", "--short", "--branch"])
capture(OUT / "archive-inputs/worktree.patch", ["git", "diff", "--binary"])
capture(OUT / "archive-inputs/support-tools-head.txt", ["git", "-C", "tt", "rev-parse", "HEAD"])
capture(OUT / "archive-inputs/support-tools-status.txt", ["git", "-C", "tt", "status", "--short", "--branch"])
capture(
    OUT / "archive-inputs/host-packages.txt",
    [str(ROOT / ".local-cmos5l/venv311/bin/python"), "-m", "pip", "freeze"],
)

docker_path = shutil.which("docker")
if docker_path:
    capture(
        OUT / "archive-inputs/image.json",
        [docker_path, "image", "inspect", "ghcr.io/librelane/librelane:3.1.0.dev3"],
    )
    capture(
        OUT / "archive-inputs/container-tool-versions.txt",
        [
            docker_path,
            "run",
            "--rm",
            "--user",
            "1000:1000",
            "ghcr.io/librelane/librelane:3.1.0.dev3",
            "python3",
            "-c",
            "import importlib.metadata as m, subprocess; print('LibreLane',m.version('librelane')); [subprocess.run(x) for x in [['openroad','-version'],['klayout','-v'],['magic','--version']]]",
        ],
    )
else:
    (OUT / "archive-inputs/image.json").write_text(
        json.dumps(
            {
                "status": "not locally rechecked",
                "reason": "docker executable is unavailable in this continuation container",
                "pinned_image": "ghcr.io/librelane/librelane:3.1.0.dev3",
                "prior_verified_identity": str(
                    ROOT / ".local-cmos5l/preserved-20261017-single-wire/image.json"
                ),
            },
            indent=2,
        )
        + "\n"
    )
    (OUT / "archive-inputs/container-tool-versions.txt").write_text(
        "Docker unavailable for a fresh query in this container.\n"
        "Pinned prior-run identity is preserved at "
        ".local-cmos5l/preserved-20261017-single-wire/container-tool-versions.txt.\n"
        "Latest-run log evidence includes Magic 8.3 revision 674; the isolated\n"
        "precheck provenance records pinned-image KLayout 0.30.9 and support-tools commit.\n"
    )

(OUT / "archive-inputs/pdk-versions.txt").write_text(
    (ROOT / ".local-cmos5l/pdk/versions.txt").read_text()
)
(OUT / "archive-inputs/environment-observation.json").write_text(
    json.dumps(
        {
            "recorded_at": datetime.datetime.now().astimezone().isoformat(),
            "execution_wrapper": "rtk unavailable; direct shell fallback explicitly authorized by user",
            "docker_available": bool(docker_path),
            "python": sys.version,
            "installed_packages": {
                name: importlib.metadata.version(name)
                for name in ("librelane", "ciel", "klayout", "gdstk", "PyYAML")
                if _package_exists(name)
            },
            "pdk_sources": (ROOT / ".local-cmos5l/pdk/ihp-sg13cmos5l/SOURCES").read_text().strip(),
            "support_tools_commit": subprocess.check_output(
                ["git", "-C", str(ROOT / "tt"), "rev-parse", "HEAD"], text=True
            ).strip(),
            "pinned_image_reference": "ghcr.io/librelane/librelane:3.1.0.dev3",
            "pinned_image_digest_from_prior_verified_archive": "sha256:d109140b8f17fc54f4fca998beb8124f4949404ec52e339eebd2250854a18b5a",
        },
        indent=2,
    )
    + "\n"
)


selected: set[Path] = set()


def include_file(path: Path) -> None:
    if not path.is_file():
        raise FileNotFoundError(path)
    selected.add(path)


def include_tree(path: Path, skip_dirs: set[str] | None = None) -> None:
    skip_dirs = skip_dirs or set()
    for candidate in path.rglob("*"):
        if any(part in skip_dirs for part in candidate.parts):
            continue
        if candidate.is_file():
            selected.add(candidate)


def include_directory_files_only(path: Path) -> None:
    for candidate in path.iterdir():
        if candidate.is_file():
            selected.add(candidate)


# The complete final view tree and every downstream report/checker stage are
# mandatory.  The detailed-router snapshots are many GiB and are deliberately
# not duplicated; the final DRT ODB/DEF and the non-snapshot DRT evidence are.
include_tree(RUN / "final")
include_tree(RUN / "precheck-work")
include_tree(RUN / "prepared")
include_tree(RUN / "scripts")
for path in RUN.iterdir():
    if path.is_file():
        include_file(path)
for stage in RUN.iterdir():
    if stage.is_dir() and stage.name[:2].isdigit() and int(stage.name[:2]) >= 11:
        include_tree(stage)
include_directory_files_only(RUN / "01-openroad-detailedrouting")

# Preserve the exact checkpoint lineage, including the failed mixed-route
# predecessor and the manifests used to prepare it.  These directories are
# small compared with the latest DRT snapshots.
for parent in PARENT_RUNS:
    include_tree(parent)

# Preserve source/configuration and the relevant replay/diagnostic helpers.
for path in sorted((ROOT / "src").glob("*.v")):
    include_file(path)
for path in (
    ROOT / "src/config.json",
    ROOT / "src/user_config.json",
    ROOT / "info.yaml",
    ROOT / "README.md",
    ROOT / ".gitignore",
    ROOT / "flow.md",
    ROOT / "decisions.md",
    ROOT / "scripts/audit-physical-signoff.py",
    ROOT / "scripts/local-harden.sh",
    ROOT / "scripts/install-cmos5l-pdk.sh",
):
    if path.is_file():
        include_file(path)
include_tree(ROOT / "agent-docs")
include_tree(ROOT / "tt/precheck")
include_tree(ROOT / "tt/tech")

for pattern in (
    "*.py",
    "*.sh",
    "*.tcl",
    "*.json",
):
    for path in (ROOT / ".local-cmos5l").glob(pattern):
        include_file(path)
for path in (
    ROOT / ".local-cmos5l/preserved-20261017-single-wire/ARCHIVE.sha256",
    ROOT / ".local-cmos5l/preserved-20261017-single-wire/MANIFEST.json",
    ROOT / ".local-cmos5l/preserved-20261017-single-wire/RESTORE.md",
    ROOT / ".local-cmos5l/preserved-20261017-single-wire/VERIFIED.json",
    ROOT / ".local-cmos5l/preserved-20261017-single-wire/container-tool-versions.txt",
    ROOT / ".local-cmos5l/preserved-20261017-single-wire/image.json",
):
    include_file(path)

# The generated capture files are part of the archive's own provenance.
include_tree(OUT / "archive-inputs")

# A single nominal extracted SPEF is what this pinned RCX run produces; its
# corner-independent use and the all-corner STA reports are retained together.
available_spefs = sorted(
    rel(path) for path in selected if path.name.endswith(".spef")
)
if available_spefs != [
    "runs/cmos5l-load-isolation-grt-to-drt-20261018/11-openroad-rcx/nom/tt_um_chimaera.nom.spef",
    "runs/cmos5l-load-isolation-grt-to-drt-20261018/final/spef/nom/tt_um_chimaera.nom.spef",
]:
    raise RuntimeError(f"unexpected extracted SPEF set: {available_spefs}")

records = []
for path in sorted(selected, key=rel):
    records.append(
        {"path": rel(path), "size": path.stat().st_size, "sha256": digest(path)}
    )
manifest = {
    "created_at": datetime.datetime.now().astimezone().isoformat(),
    "source_run": rel(RUN),
    "meaning": "Completed physical ECO continuation; setup/hold and physical/precheck gates pass, max-slew/max-cap electrical cleanup remains open",
    "archive_scope": {
        "final_views": "actual final extracted implementation, not only prepared pre-DRT ODB",
        "corner_spef_note": "RCX emitted the nominal SPEF view used by all three STA corners; both stage and final copies are retained",
        "detailed_router_snapshots": "excluded from this preservation archive because drt-run-* consumes about 8 GiB; final DRT views and non-snapshot DRT evidence are retained",
        "parent_lineage": [rel(path) for path in PARENT_RUNS],
        "baseline_archive": "existing .local-cmos5l/preserved-20261017-single-wire/routed-baseline.tar.gz remains separate and unchanged",
    },
    "verified_result": json.loads((RUN / "COMPLETION.json").read_text()),
    "final_hashes": {
        "odb": digest(RUN / "final/odb/tt_um_chimaera.odb"),
        "gds": digest(RUN / "final/gds/tt_um_chimaera.gds"),
        "resolved": digest(RUN / "resolved.json"),
    },
    "available_spefs": available_spefs,
    "files": records,
}
(OUT / "MANIFEST.json").write_text(json.dumps(manifest, indent=2) + "\n")
(OUT / "SHA256SUMS").write_text(
    "".join(f"{item['sha256']}  {item['path']}\n" for item in records)
)

archive = OUT / "cmos5l-load-isolation-grt-to-drt-20261018.tar.gz"
with tarfile.open(archive, "w:gz", compresslevel=2, dereference=True) as tar:
    for path in sorted(selected, key=rel):
        tar.add(path, arcname=rel(path), recursive=False)
archive_hash = digest(archive)
(OUT / "ARCHIVE.sha256").write_text(f"{archive_hash}  {archive.name}\n")

# Validate every tar member against the source manifest before declaring the
# archive usable.  This catches partial writes and symlink mistakes.
expected = {item["path"]: item for item in records}
seen: set[str] = set()
with tarfile.open(archive, "r:gz") as tar:
    for member in tar:
        if not member.isfile():
            raise RuntimeError(f"unexpected non-file archive member: {member.name}")
        if member.name not in expected:
            raise RuntimeError(f"unexpected archive member: {member.name}")
        with tar.extractfile(member) as stream:
            if stream is None:
                raise RuntimeError(f"cannot read archive member: {member.name}")
            got = hashlib.file_digest(stream, "sha256").hexdigest()
        if got != expected[member.name]["sha256"]:
            raise RuntimeError(f"archive member hash mismatch: {member.name}")
        seen.add(member.name)
if seen != set(expected):
    raise RuntimeError(f"archive member set differs: missing {set(expected) - seen}")

(OUT / "RESTORE.md").write_text(
    f"""# Restore the October 18/19 routed/extracted ECO result

This preservation directory keeps the actual final extracted implementation
from `{rel(RUN)}`, including final ODB/DEF/netlists/SDC/SPEF/GDS/LEF views,
all-corner extracted STA and signoff reports, completion and precheck evidence,
the exact resolved configuration, preparation scripts, checkpoint lineage,
matched PDK views/rules and the working-tree provenance.  It does **not**
replace `.local-cmos5l/preserved-20261017-single-wire/`; that earlier baseline
remains a separate archive.

## Verify the preservation directory

From this directory, verify the archive hash with:

```text
rtk proxy sha256sum -c ARCHIVE.sha256
```

If the RTK wrapper is unavailable, the equivalent direct command is:

```text
sha256sum -c ARCHIVE.sha256
```

## Restore into a new directory

Do not extract over the live repository.  Create a new empty directory and
extract the archive there:

```text
mkdir /absolute/path/to/new-chimaera-restore
rtk proxy tar -xzf {archive.name} -C /absolute/path/to/new-chimaera-restore
```

Then, from the new directory, verify the extracted source files:

```text
rtk proxy sha256sum -c SHA256SUMS
```

Use the direct `tar` and `sha256sum` commands only when RTK is unavailable.
The manifest paths are workspace-relative and the JSON files retain original
absolute paths as evidence; remap paths explicitly before replaying in the new
directory.  Do not apply `archive-inputs/worktree.patch` automatically.

## Result boundary

The preserved result passes setup/hold, routing, antenna, Magic/KLayout DRC,
LVS, GDS generation and isolated Tiny Tapeout precheck **with the 92-cell
physical ECO**.  It is not full signoff: four max-cap violations remain in
each corner, 25 max-slew violations remain at the slow corner, and the
reported 428 max-fanout findings are retained for separate classification.
Phase 7 and submission reproducibility remain open.

The archive intentionally excludes only the three `drt-run-*` detailed-router
snapshot directories, which consume about 8 GiB.  It retains the final DRT
views, non-snapshot DRT logs/state/ODB/DEF evidence, all downstream stages and
the prepared checkpoint.  The manifest records this scope explicitly.
"""
)

verified = {
    "archive_sha256": archive_hash,
    "verified_files": len(records),
    "verified_at": datetime.datetime.now().astimezone().isoformat(),
    "free_bytes_before": free_before,
    "free_bytes_after": shutil.disk_usage(ROOT).free,
    "source_run": rel(RUN),
    "final_odb_sha256": digest(RUN / "final/odb/tt_um_chimaera.odb"),
    "final_gds_sha256": digest(RUN / "final/gds/tt_um_chimaera.gds"),
    "resolved_sha256": digest(RUN / "resolved.json"),
    "tar_members_verified": len(seen),
}
(OUT / "VERIFIED.json").write_text(json.dumps(verified, indent=2) + "\n")

metadata = (
    "ARCHIVE.sha256",
    "MANIFEST.json",
    "RESTORE.md",
    "SHA256SUMS",
    "VERIFIED.json",
)
(OUT / "PROVENANCE.sha256").write_text(
    "".join(f"{digest(OUT / name)}  {name}\n" for name in metadata)
)

print(
    json.dumps(
        {
            "archive": str(archive),
            "archive_sha256": archive_hash,
            "verified_files": len(records),
            "tar_members_verified": len(seen),
            "free_bytes_after": shutil.disk_usage(ROOT).free,
        },
        indent=2,
    )
)
