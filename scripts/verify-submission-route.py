#!/usr/bin/env python3
"""Verify the configured Tiny Tapeout RTL or authorized custom-GDS route.

Checks local consistency and optional downloaded artifact identity. This does
not submit to the portal or establish shuttle acceptance.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any


# Tile allocations this project may claim; the pinned tile table below must agree.
ALLOCATIONS = {"6x4": [0, 0, 1289.28, 710.64], "8x4": [0, 0, 1724.16, 710.64]}
EXPECTED_DIE = ALLOCATIONS["6x4"]
EXPECTED_PDK = "ihp-sg13cmos5l"
TOP_RE = re.compile(r"^\s*top_module:\s*[\"']?([A-Za-z0-9_]+)")
TILES_RE = re.compile(r"^\s*tiles:\s*[\"']?([^\"'#\s]+)")


def read_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text())
    if not isinstance(value, dict):
        raise ValueError(f"expected JSON object in {path}")
    return value


def info_values(path: Path) -> tuple[str, str]:
    top = None
    tiles = None
    for line in path.read_text().splitlines():
        if top is None:
            match = TOP_RE.search(line)
            if match:
                top = match.group(1)
        if tiles is None:
            match = TILES_RE.search(line)
            if match:
                tiles = match.group(1)
    if top is None or tiles is None:
        raise ValueError(f"top_module or tiles missing from {path}")
    return top, tiles


def require_file(path: Path, required: list[str]) -> None:
    if not path.is_file() or path.stat().st_size == 0:
        required.append(str(path))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path("."))
    parser.add_argument(
        "--submission-dir",
        type=Path,
        help="optional official tt_submission directory to validate",
    )
    parser.add_argument("--expected-commit", help="require this exact full revision in the published marker")
    parser.add_argument("--workflow-url", help="require this exact Actions URL in the published marker")
    args = parser.parse_args()
    if args.workflow_url and not args.expected_commit:
        parser.error("--workflow-url requires --expected-commit")
    if args.expected_commit is not None and (
        not args.submission_dir or not re.fullmatch(r"[0-9a-f]{40}", args.expected_commit)
    ):
        parser.error("--expected-commit requires --submission-dir and a full lowercase Git SHA")
    repo = args.repo.resolve()
    errors: list[str] = []

    top, tiles = info_values(repo / "info.yaml")
    if tiles not in ALLOCATIONS:
        errors.append(f"info.yaml tiles={tiles!r}, expected one of {sorted(ALLOCATIONS)}")
    EXPECTED_DIE = ALLOCATIONS.get(tiles, ALLOCATIONS["6x4"])
    config = read_json(repo / "src/config.json")
    if config.get("CLOCK_PERIOD") != 20:
        errors.append(f"src/config.json CLOCK_PERIOD={config.get('CLOCK_PERIOD')!r}")
    tile_file = repo / "tt/tech/ihp-sg13cmos5l/tile_sizes.yaml"
    if not tile_file.is_file():
        parser.error(
            f"Missing {tile_file}. Install the pinned Tiny Tapeout support tools in tt/ "
            "as described in docs/verification.md#package-and-publication."
        )
    tile_table = tile_file.read_text()
    expected_entry = f'{tiles}: "0 0 {EXPECTED_DIE[2]} {EXPECTED_DIE[3]}"'
    if expected_entry not in tile_table:
        errors.append(f"pinned IHP tile table does not contain {expected_entry}")

    workflow = (repo / ".github/workflows/gds.yaml").read_text()
    if args.expected_commit is not None and "TinyTapeout/tt-gds-action/custom_gds@" not in workflow:
        parser.error("--expected-commit requires a custom GDS workflow")
    if "TinyTapeout/tt-gds-action/custom_gds@" in workflow:
        manifest = read_json(repo / "submission/MANIFEST.json")
        action = manifest["tools"]["custom_gds_action_commit"]
        tools = manifest["tools"]["support_tools_commit"]
        for needle in (f"custom_gds@{action}", f"precheck@{action}", f"gl_test@{action}", f"tools-ref: {tools}", "pdk: ihp-sg13cmos5l"):
            if needle not in workflow:
                errors.append(f"custom workflow missing {needle}")
        checked = subprocess.run([sys.executable, str(repo / "scripts/verify-custom-gds.py"), "--package", str(repo / "submission")])
        if checked.returncode:
            errors.append("custom package integrity failed")
        if args.submission_dir:
            submission = args.submission_dir.resolve()
            for local, published in ((f"gds/{top}.gds", f"{top}.gds"), (f"lef/{top}.lef", f"{top}.lef"), (f"nl/{top}.nl.v", f"{top}.v")):
                path = submission / published
                if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != manifest["files"][local]["sha256"]:
                    errors.append(f"published file differs from package: {published}")
            if read_json(submission / "pdk.json").get("PDK") != EXPECTED_PDK:
                errors.append("published custom GDS has the wrong PDK")
            marker = read_json(submission / "commit_id.json")
            if args.workflow_url and marker.get("workflow_url") != args.workflow_url:
                errors.append("published marker points to a different workflow run")
            if not re.fullmatch(r"[0-9a-f]{40}", marker.get("commit", "")):
                errors.append("published commit marker is missing a valid revision")
            elif args.expected_commit is not None and marker["commit"] != args.expected_commit:
                errors.append(f"published commit {marker['commit']} differs from {args.expected_commit}")
        for error in errors:
            print(f"FAIL: {error}")
        if errors:
            return 1
        print("PASS: authorized custom-GDS route and package identity are consistent")
        print("Fanout readiness, hosted checks and portal acceptance remain separate.")
        return 0
    if "TinyTapeout/tt-gds-action@ihp-cmos5l" not in workflow:
        errors.append("gds workflow is not pinned to tt-gds-action@ihp-cmos5l")
    if "pdk: ihp-sg13cmos5l" not in workflow:
        errors.append("gds workflow does not select ihp-sg13cmos5l")
    if "precheck@ihp-cmos5l" not in workflow or "gl_test@ihp-cmos5l" not in workflow:
        errors.append("gds workflow does not use the pinned precheck/gl_test actions")

    print(f"Repository route: top={top}, tiles={tiles}, pdk={EXPECTED_PDK}, clock=20 ns")
    print("Hosted lineage: checkout -> pinned gds action -> tt_submission artifact")

    if args.submission_dir:
        submission = args.submission_dir.resolve()
        required: list[str] = []
        for name in ("pdk.json", "resolved.json", "commit_id.json"):
            require_file(submission / name, required)
        for name in (
            f"{top}.gds",
            f"{top}.lef",
            f"{top}.v",
        ):
            require_file(submission / name, required)
        require_file(submission / "stats/metrics.csv", required)
        require_file(submission / "stats/synthesis-stats.txt", required)
        spefs = list(submission.glob("*.spef"))
        if not spefs:
            errors.append("submission artifact has no SPEF file")
        if required:
            errors.extend(f"missing or empty artifact: {path}" for path in required)
        else:
            pdk = read_json(submission / "pdk.json")
            resolved = read_json(submission / "resolved.json")
            marker = read_json(submission / "commit_id.json")
            if pdk.get("PDK") != EXPECTED_PDK:
                errors.append(f"submission pdk.json PDK={pdk.get('PDK')!r}")
            if resolved.get("CLOCK_PERIOD") != 20:
                errors.append("submission resolved.json does not retain CLOCK_PERIOD=20")
            if resolved.get("DIE_AREA") != EXPECTED_DIE:
                errors.append(
                    f"submission resolved.json DIE_AREA={resolved.get('DIE_AREA')!r}"
                )
            if not marker.get("commit"):
                errors.append("submission commit_id.json has no source commit")
            print(f"Artifact contract: {len(spefs)} SPEF file(s), commit={marker.get('commit')}")

    if errors:
        for error in errors:
            print(f"FAIL: {error}")
        return 1
    print("PASS: supported repository/artifact route is structurally consistent")
    print("Caveat: this does not establish acceptance of a custom local ECO artifact.")
    print("Reproducibility: action/tool branch refs can move; immutable pins need separate review.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
