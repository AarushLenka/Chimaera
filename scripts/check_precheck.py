"""Require all checks for the selected IHP precheck in both published reports."""
import argparse
from pathlib import Path
import xml.etree.ElementTree as ET

ORIGINAL = (
    "KLayout pin label overlapping drawing", "KLayout SG13CMOS5L DRC",
    "KLayout zero area", "KLayout Checks", "Pin check", "Boundary check",
    "Layer check", "Cell name check", "Analog pin check",
)
CHECKS = {"gds": ORIGINAL, "shuttle": ORIGINAL + ("Verilog syntax check",)}


def verify(reports, route):
    expected = CHECKS[route]
    xml = ET.parse(reports / "results.xml")
    names = tuple(case.get("name") for case in xml.findall(".//testcase"))
    if names != expected or any(xml.findall(".//" + tag) for tag in ("error", "failure", "skipped")):
        raise ValueError(f"{route} requires {len(expected)} passing prechecks at {reports}")
    rows = [line for line in (reports / "results.md").read_text().splitlines()
            if line.startswith("| ") and line != "| Check | Result |"]
    if rows != [f"| {name} | ✅ |" for name in expected]:
        raise ValueError(f"markdown disagrees with precheck XML at {reports}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("route", choices=CHECKS)
    parser.add_argument("reports", type=Path)
    args = parser.parse_args()
    verify(args.reports, args.route)
    print(f"PASS: {len(CHECKS[args.route])} {args.route} prechecks, XML and Markdown")
