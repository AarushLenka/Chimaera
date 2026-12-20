"""Check case membership, decoded results, exact raw parity and recorded hashes."""
import argparse
import hashlib
import json
from pathlib import Path
import runpy

ROOT = Path(__file__).resolve().parents[1]
suite = runpy.run_path(str(ROOT / "scripts/pin-tests.py"))


def verify(rtl, gates=None, *, group=None, sweeps=False):
    names = suite["SWEEPS"] if sweeps else suite["GROUPS"].get(group, suite["CASES"])
    report = ROOT / "docs" / ("sweep-results.json" if sweeps else "pin-results.json")
    expected = json.loads(report.read_text())
    hashes = json.loads((ROOT / "docs/pin-hashes.json").read_text())
    if set(expected) != set(suite["SWEEPS"] if sweeps else suite["CASES"]):
        raise SystemExit(f"inventory mismatch: {report}")
    if set(hashes) != set(suite["CASES"] + suite["SWEEPS"]):
        raise SystemExit("trace inventory mismatch")
    reference = {name: expected[name] for name in names}
    for path in [rtl] + ([gates] if gates else []):
        if json.loads((path / "results.json").read_text()) != reference:
            raise SystemExit(f"decoded results differ: {path}")
    for name, case in reference.items():
        for filename in ("pins.in", "pins.out"):
            path = Path("test_" + name) / filename
            data = (rtl / path).read_bytes()
            if gates and data != (gates / path).read_bytes():
                raise SystemExit(f"RTL and gates differ: {path}")
            if data.count(b"\n") != case["cycles"] or hashlib.sha256(data).hexdigest() != hashes[name][filename]:
                raise SystemExit(f"capture differs from recorded evidence: {path}")
    total = sum(case["cycles"] for case in reference.values())
    level = "RTL and gates" if gates else "RTL"
    print(f"PASS: {level}, {len(names)} cases, {total:,} clocks, both files and decoded results")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rtl", type=Path)
    parser.add_argument("gates", type=Path, nargs="?")
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument("--group", choices=suite["GROUPS"])
    selection.add_argument("--rtl-sweeps", action="store_true")
    args = parser.parse_args()
    if args.rtl_sweeps and args.gates:
        parser.error("exhaustive sweeps use RTL only")
    verify(args.rtl, args.gates, group=args.group, sweeps=args.rtl_sweeps)
