#!/usr/bin/env python3
"""Bind a reviewed checkout to the frozen g7b sources and publication inputs.

Use alongside verify-custom-gds.py for the complete physical package. This tests
identity, not source-to-layout equivalence. The original build SHA is unknown.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess


MANIFEST = "e1e212565f1a3b7ed69042b63bc1fc74d8f3f562dc2d9bd7fd78220fd52a9247"
CONFIG = "46f5234857a31fdc45f306e8c22bd81f98f0b4cda1003d88e04cf4991428deca"
# Reviewed descriptions for all 24 pins and yaml_version, after the project block.
PINOUT = "230a363e47603713aa0fc8bf54f9c7fb995c6d2c566b6b72c1eb6a9e4831d90f"
# Review whole publication jobs, including paths, permissions, action and tool
# pins, before admitting a change. Avoid parsing a subset of YAML as executable CI.
WORKFLOWS = {
    "gds": "d81a6e4169286f789cd93e87254c303e33586ec1ffdf89bfd5a753dc53872676",
    "shuttle": "74fcd14ca1ee3f908c7b397444c6012e69f9c38e088c66cb1e1e90770472bac6",
}


def verify(path, expected):
    with path.open("rb") as stream:
        if path.is_symlink() or hashlib.file_digest(stream, "sha256").hexdigest() != expected:
            raise ValueError(f"reviewed digest mismatch at {path}")
    return expected


def project(block):
    # Only whole comment lines in the metadata header may change freely.
    return [line for line in block.splitlines() if not line.lstrip().startswith("#")]


def check(root):
    package = root / "submission"
    manifest = package / "MANIFEST.json"
    verify(manifest, MANIFEST)
    data = json.loads(manifest.read_text())
    snapshot = package / "evidence/source"
    files = data["files"]
    names = {name.removeprefix("evidence/source/") for name in files
             if name.startswith("evidence/source/src/")}
    for base in (root, snapshot):
        actual = {file.relative_to(base).as_posix() for file in (base / "src").rglob("*")
                  if file.suffix.lower() in {".v", ".sv", ".svh", ".vh"}}
        if actual != names or len(names) != 14:
            raise ValueError(f"RTL file set differs at {base}: {sorted(actual ^ names)}")
    rtl = {}
    for name in sorted(names):
        expected = files[f"evidence/source/{name}"]["sha256"]
        verify(snapshot / name, expected)
        rtl[name] = verify(root / name, expected)
    verify(root / "src/config.json", CONFIG)
    info = snapshot / "info.yaml"
    archived = verify(info, files["evidence/source/info.yaml"]["sha256"])
    live = (root / "info.yaml").read_bytes()
    header, pins = live.decode().split("pinout:\n")
    if project(header) != project(info.read_text().split("pinout:\n")[0]):
        raise ValueError("project fields differ from the archived project")
    if hashlib.sha256(pins.encode()).hexdigest() != PINOUT:
        raise ValueError("pinout or format differs from reviewed metadata")
    views = {}
    top = data["top_module"]
    for path in (f"gds/{top}.gds", f"lef/{top}.lef", f"nl/{top}.nl.v", "evidence/resolved.json"):
        views[path] = verify(package / path, files[path]["sha256"])
    routes = {}
    for name, digest in WORKFLOWS.items():
        path = root / f".github/workflows/{name}.yaml"
        verify(path, digest)
        text = path.read_text()
        routes[name] = {"workflow_sha256": digest,
                        "action": re.search(r"custom_gds@([a-f0-9]{40})", text)[1],
                        "support_tools": re.search(r"tools-ref: ([a-f0-9]{40})", text)[1]}
    return {
        **{key: data[key] for key in ("build_source_commit", "top_module", "pdk",
                                     "tiles", "clock_period_ns", "tools", "build_run")},
        "rtl_sha256": rtl, "views_sha256": views, "manifest_sha256": MANIFEST,
        "config_sha256": CONFIG, "routes": routes, "archived_info_sha256": archived,
        "checkout_info_sha256": hashlib.sha256(live).hexdigest(),
    }


def revision():
    sha = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    if os.environ.get("GITHUB_SHA", sha) != sha:
        raise ValueError("checkout differs from GITHUB_SHA")
    if subprocess.check_output(["git", "status", "--porcelain", "--untracked-files=no"]):
        raise ValueError("receipt requires a clean tracked checkout")
    return sha


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--receipt", type=Path, help="write a new JSON file for the verified commit")
    args = parser.parse_args()
    try:
        result = check(Path.cwd())
        if args.receipt:
            result["checkout"] = revision()
            with args.receipt.open("x") as stream:
                print(json.dumps(result, indent=2, sort_keys=True), file=stream)
    except (ValueError, OSError, subprocess.CalledProcessError) as exc:
        raise SystemExit(f"FAIL: {exc}") from exc
    print("PASS: 14 frozen RTL sources, metadata, config, views and publication workflows")


if __name__ == "__main__":
    main()
