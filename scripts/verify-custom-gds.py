#!/usr/bin/env python3
"""Verify custom GDS package integrity; --require-ready also enforces release gates."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET

# Competition tile allocations the package may claim, with the die they permit.
ALLOCATIONS = {"6x4": [0, 0, 1289.28, 710.64], "8x4": [0, 0, 1724.16, 710.64]}


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package", type=Path, default=Path("submission"))
    parser.add_argument("--require-ready", action="store_true")
    args = parser.parse_args()
    package = args.package.resolve()
    manifest = json.loads((package / "MANIFEST.json").read_text())
    errors = []
    if (manifest["top_module"], manifest["pdk"], manifest["clock_period_ns"]) != ("tt_um_chimaera", "ihp-sg13cmos5l", 20):
        errors.append("wrong top/PDK/clock")
    if manifest["tiles"] not in ALLOCATIONS:
        errors.append(f"unsupported tile allocation {manifest['tiles']}")
        expected_die = ALLOCATIONS["6x4"]
    else:
        expected_die = ALLOCATIONS[manifest["tiles"]]
    for name, expected in manifest["files"].items():
        path = (package / name).resolve()
        if not path.is_relative_to(package) or not path.is_file():
            errors.append(f"missing or unsafe file: {name}")
        elif path.stat().st_size != expected["bytes"] or sha(path) != expected["sha256"]:
            errors.append(f"hash/size mismatch: {name}")
    top = manifest["top_module"]
    for name in (f"gds/{top}.gds", f"lef/{top}.lef", f"nl/{top}.nl.v", f"stub/{top}.v", "evidence/resolved.json", "evidence/final/metrics.json"):
        if name not in manifest["files"]:
            errors.append(f"required file absent from manifest: {name}")
    config = json.loads((package / "evidence/resolved.json").read_text())
    if config["CLOCK_PERIOD"] != 20 or config["DIE_AREA"] != expected_die:
        errors.append(f"resolved clock/die differs from the required {manifest['tiles']}/20 ns")
    lef = (package / f"lef/{top}.lef").read_text()
    size = re.search(r"SIZE\s+([\d.]+)\s+BY\s+([\d.]+)\s*;", lef)
    if size is None or [float(x) for x in size.groups()] != expected_die[2:]:
        errors.append(f"LEF size is not the required {manifest['tiles']} die")
    def ports(text):
        result = {}
        for direction, high, low, name in re.findall(r"^\s*(input|output|inout)\s+(?:\[(\d+):(\d+)\]\s*)?(\w+)\s*;", text, re.M):
            if high:
                for bit in range(min(int(high), int(low)), max(int(high), int(low)) + 1):
                    result[f"{name}[{bit}]"] = direction.upper()
            else:
                result[name] = direction.upper()
        return result
    physical_ports = ports((package / f"stub/{top}.v").read_text())
    lef_ports = dict(re.findall(r"^[ \t]*PIN[ \t]+(\S+)\s+DIRECTION\s+(INPUT|OUTPUT|INOUT)\s*;", lef, re.M))
    if physical_ports != lef_ports:
        errors.append("stub port names, widths or directions differ from LEF")
    logic_ports = ports((package / f"nl/{top}.nl.v").read_text())
    if logic_ports != {k:v for k,v in physical_ports.items() if k not in {"VPWR", "VGND"}}:
        errors.append("functional netlist interface differs from the physical stub")
    if sha(package / f"gds/{top}.gds") != manifest["gds_sha256"]:
        errors.append("GDS hash does not match manifest")
    original = package / "evidence/original-precheck"
    provenance = json.loads((original / "PROVENANCE.json").read_text())
    if provenance["exit_code"] != 0 or provenance["gds_sha256"] != manifest["gds_sha256"]:
        errors.append("original precheck does not pass for these exact GDS bytes")
    xml = ET.parse(original / "precheck/reports/results.xml")
    if xml.findall(".//failure") or xml.findall(".//error") or not xml.findall(".//testcase"):
        errors.append("original precheck XML has failures or no checks")
    metrics = json.loads((package / "evidence/final/metrics.json").read_text())
    fanout = {key: value for key, value in metrics.items() if key.startswith("design__max_fanout_violation__count__corner:")}
    if len(fanout) != 3:
        errors.append("missing all-corner fanout metrics")
    status = manifest["status"]
    if status.get("package_precheck") == "PASS":
        fresh = ET.parse(package / "evidence/package-precheck/reports/results.xml")
        if not fresh.findall(".//testcase") or any(fresh.findall(".//" + tag) for tag in ("failure", "error", "skipped")):
            errors.append("fresh package precheck XML does not pass")
    if status.get("package_gate_simulation") == "PASS_6_OF_6_ZERO_DELAY":
        gates = ET.parse(package / "evidence/package-gate-simulation/results.xml")
        if len(gates.findall(".//testcase")) != 6 or any(gates.findall(".//" + tag) for tag in ("failure", "error", "skipped")):
            errors.append("packaged gate simulation does not pass all six tests")
    if args.require_ready:
        disposition = status.get("fanout")
        if any(value != 0 for value in fanout.values()):
            if disposition != "ACCEPTED_BY_ORGANIZER":
                errors.append(f"unresolved max-fanout findings: {fanout}")
            else:
                # A non-zero count clears only against a recorded decision by the
                # competition organiser that matches these exact per-corner counts.
                record = package / "evidence/organizer-disposition.json"
                try:
                    decision = json.loads(record.read_text())
                except (OSError, ValueError):
                    errors.append("fanout is ACCEPTED_BY_ORGANIZER but no disposition record exists")
                else:
                    recorded = decision.get("counts") or {}
                    if recorded != {key.rsplit(":", 1)[1]: value for key, value in fanout.items()}:
                        errors.append(f"disposition counts {recorded} do not match signoff {fanout}")
                    for field in ("source", "statement", "received_on"):
                        if not decision.get(field):
                            errors.append(f"disposition record is missing {field}")
        elif disposition not in ("PASS", "ACCEPTED_BY_ORGANIZER"):
            errors.append(f"fanout disposition is {disposition}")
        for key, expected in (("recorded_physical_audit", "PASS"), ("original_precheck", "PASS"),
                              ("package_precheck", "PASS"), ("package_gate_simulation", "PASS_6_OF_6_ZERO_DELAY")):
            if status.get(key) != expected:
                errors.append(f"required local gate {key} is {status.get(key)}")
        for corner in ("nom_fast_1p32V_m40C", "nom_slow_1p08V_125C", "nom_typ_1p20V_25C"):
            for kind in ("setup", "hold"):
                slack = metrics.get(f"timing__{kind}__ws__corner:{corner}")
                if slack is None or slack < 0:
                    errors.append(f"missing or negative {corner} {kind} slack")
                for name in (f"timing__{kind}__tns", f"timing__{kind}_vio__count"):
                    if metrics.get(f"{name}__corner:{corner}") != 0:
                        errors.append(f"missing or failing {corner} {name}")
            for kind in ("slew", "cap"):
                if metrics.get(f"design__max_{kind}_violation__count__corner:{corner}") != 0:
                    errors.append(f"missing or failing {corner} {kind}")
    for error in errors:
        print(f"FAIL: {error}")
    if errors:
        return 1
    print(f"PASS: {len(manifest['files'])} package hashes; {manifest['tiles']}/20 ns; exact GDS has passing recorded precheck")
    print("Fanout counts: " + ", ".join(f"{key.rsplit(':', 1)[1]}={value}" for key, value in fanout.items()))
    print("Hosted precheck, gate simulation and portal acceptance are separate gates.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
