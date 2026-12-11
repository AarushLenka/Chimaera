#!/usr/bin/env python3
"""Run the pinned read-only OpenROAD grid/bbox evidence probe.

This is deliberately separate from the physical flow.  It mounts the
repository read-only, uses the pinned LibreLane image, and runs
``scripts/check-eco-grid.tcl`` against an already completed final ODB.  The
probe writes only a temporary metrics/report directory in ``/tmp`` and copies
the resulting metrics JSON to a new caller-selected evidence file. A companion
``.evidence`` directory retains stdout, stderr, grid reports and provenance,
including on failure.

The probe does not repair, route, extract, or rewrite the ODB.  It is useful for
filling the two provenance metrics that the standalone physical auditor cannot
infer safely from an IR-drop report alone.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any


PINNED_IMAGE = (
    "ghcr.io/librelane/librelane@sha256:"
    "d109140b8f17fc54f4fca998beb8124f4949404ec52e339eebd2250854a18b5a"
)
TOP = "tt_um_chimaera"
SLOW_CORNER = "nom_slow_1p08V_125C"


def load_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text())
    if not isinstance(value, dict):
        raise ValueError(f"expected JSON object: {path}")
    return value


def relative_container_path(path: Path, repo: Path) -> str:
    try:
        relative = path.resolve().relative_to(repo.resolve())
    except ValueError as error:
        raise ValueError(f"path is outside the repository mount: {path}") from error
    return f"/workspace/{relative.as_posix()}"


def find_slow_lib(run_dir: Path) -> Path:
    for config_path in (
        run_dir / "12-openroad-stapostpnr/config.json",
        *sorted(run_dir.glob("*-openroad-stapostpnr/config.json")),
        run_dir / "resolved.json",
    ):
        if not config_path.is_file():
            continue
        config = load_json(config_path)
        cell_libs = config.get("CELL_LIBS")
        if not isinstance(cell_libs, dict):
            continue
        files = cell_libs.get(SLOW_CORNER)
        if isinstance(files, list) and files:
            return Path(files[0]).resolve()
    raise FileNotFoundError("could not locate the slow-corner standard-cell Liberty")


def build_command(
    repo: Path,
    run_dir: Path,
    work_dir: Path,
    image: str,
) -> list[str]:
    odb = run_dir / f"final/odb/{TOP}.odb"
    liberty = find_slow_lib(run_dir)
    metrics = "/probe/grid.metrics.json"
    report_prefix = "/probe/grid"
    return [
        "docker",
        "run",
        "--rm",
        "--user",
        "1000:1000",
        "--mount",
        f"type=bind,src={repo},dst=/workspace,readonly",
        "--mount",
        f"type=bind,src={work_dir},dst=/probe",
        "--workdir",
        "/workspace",
        "--env",
        f"CHIMAERA_CHECK_ODB={relative_container_path(odb, repo)}",
        "--env",
        f"CHIMAERA_CHECK_LIB={relative_container_path(liberty, repo)}",
        "--env",
        f"CHIMAERA_CHECK_REPORT_PREFIX={report_prefix}",
        image,
        "openroad",
        "-no_splash",
        "-exit",
        "-metrics",
        metrics,
        "/workspace/scripts/check-eco-grid.tcl",
    ]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_dir", type=Path)
    parser.add_argument("output", type=Path, help="new JSON evidence file")
    parser.add_argument("--image", default=PINNED_IMAGE)
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="print the pinned Docker command without contacting Docker",
    )
    args = parser.parse_args()
    if args.image != PINNED_IMAGE:
        parser.error("this evidence probe requires the pinned image digest")

    repo = Path(__file__).resolve().parents[1]
    run_dir = args.run_dir.resolve()
    output = args.output.resolve()
    odb = run_dir / f"final/odb/{TOP}.odb"
    if not (run_dir / "resolved.json").is_file():
        raise FileNotFoundError(f"missing resolved.json: {run_dir}")
    if not odb.is_file() or odb.stat().st_size == 0:
        raise FileNotFoundError(f"missing final ODB: {odb}")
    if output.exists():
        raise FileExistsError(f"refusing to overwrite evidence: {output}")
    evidence_dir = output.with_suffix(".evidence")
    if evidence_dir.exists():
        raise FileExistsError(f"refusing to overwrite evidence: {evidence_dir}")

    with tempfile.TemporaryDirectory(prefix="chimaera-grid-probe-") as temp:
        work_dir = Path(temp)
        # The container deliberately runs as the non-root Tiny Tapeout user.
        # Give that user access only to this disposable probe directory.
        os.chmod(work_dir, 0o777)
        command = build_command(repo, run_dir, work_dir, args.image)
        print("Pinned image:", args.image)
        print("Read-only ODB:", odb)
        print("Command:", " ".join(command))
        if args.dry_run:
            return 0

        completed = subprocess.run(command, text=True, capture_output=True)
        evidence_dir.mkdir(parents=True)
        (evidence_dir / "stdout.log").write_text(completed.stdout)
        (evidence_dir / "stderr.log").write_text(completed.stderr)
        for artifact in work_dir.iterdir():
            if artifact.is_file():
                shutil.copyfile(artifact, evidence_dir / artifact.name)
        provenance = {
            "image": args.image,
            "command": command,
            "exit_code": completed.returncode,
            "input_sha256": {
                str(path): hashlib.sha256(path.read_bytes()).hexdigest()
                for path in (odb, find_slow_lib(run_dir), repo / "scripts/check-eco-grid.tcl")
            },
        }
        (evidence_dir / "PROVENANCE.json").write_text(json.dumps(provenance, indent=2) + "\n")
        if completed.stdout:
            print(completed.stdout, end="")
        if completed.stderr:
            print(completed.stderr, end="")
        if completed.returncode != 0:
            print(f"OpenROAD probe failed with exit code {completed.returncode}")
            return completed.returncode or 1

        metrics_path = work_dir / "grid.metrics.json"
        if not metrics_path.is_file():
            raise FileNotFoundError(f"probe did not create {metrics_path}")
        metrics = load_json(metrics_path)
        required = {
            "design__die__bbox",
            "design__power_grid_violation__count",
            "chimaera__checked_odb__sha256",
        }
        missing = sorted(required - metrics.keys())
        if missing:
            raise ValueError(f"probe metrics missing required keys: {missing}")
        output.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(metrics_path, output)

    print(f"Wrote read-only grid/bbox evidence: {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
