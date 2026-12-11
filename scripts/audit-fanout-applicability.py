#!/usr/bin/env python3
"""Classify post-PNR max-fanout findings without changing signoff metrics.

The LibreLane/OpenSTA report can expose a different max-fanout limit from the
resolved SDC constraint.  This read-only audit keeps those facts separate and
classifies the findings by the generated instance name.  It deliberately does
not turn the findings into a pass, suppress them, or change the clock tree.

Exit status is zero when the current reports are internally consistent.  The
printed classification may still be ``APPLICABLE_UNRESOLVED``; that is an
engineering disposition, not a signoff pass.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path
from typing import Any


CORNERS = (
    "nom_fast_1p32V_m40C",
    "nom_slow_1p08V_125C",
    "nom_typ_1p20V_25C",
)
EXPECTED_DIE = [0, 0, 1289.28, 710.64]
FANOUT_ROW = re.compile(
    r"^\s*(?P<pin>\S+)\s+(?P<limit>\d+)\s+(?P<fanout>\d+)"
    r"(?:\s+(?P<slack>-?\d+))?\s+\(VIOLATED\)\s*$"
)
FANOUT_LIMIT = re.compile(r"^\s*set_max_fanout\s+([0-9.eE+-]+)")
LIBERTY_DEFAULT = re.compile(r"\bdefault_max_fanout\s*:\s*([0-9.eE+-]+)")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text())
    if not isinstance(value, dict):
        raise ValueError(f"expected JSON object: {path}")
    return value


def parse_fanout_report(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    in_section = False
    for line in path.read_text().splitlines():
        stripped = line.strip().lower()
        if stripped == "max fanout":
            in_section = True
            continue
        if in_section and stripped in {"max capacitance", "max slew"}:
            break
        if not in_section:
            continue
        match = FANOUT_ROW.match(line)
        if match is None:
            continue
        pin = match.group("pin")
        instance = pin.rsplit("/", 1)[0]
        if instance.startswith("clkbuf_"):
            category = "clock"
            reason = "generated CTS instance prefix clkbuf_"
        elif instance.startswith("eco_load_"):
            category = "ECO signal"
            reason = "physical ECO instance prefix eco_load_"
        else:
            category = "signal"
            reason = "non-clock, non-ECO generated instance"
        rows.append(
            {
                "pin": pin,
                "instance": instance,
                "limit": int(match.group("limit")),
                "fanout": int(match.group("fanout")),
                "slack": (
                    None
                    if match.group("slack") is None
                    else int(match.group("slack"))
                ),
                "category": category,
                "classification_reason": reason,
            }
        )
    if not rows:
        raise ValueError(f"no max-fanout rows found in {path}")
    return rows


def parse_sdc_limit(path: Path) -> float:
    for line in path.read_text().splitlines():
        match = FANOUT_LIMIT.match(line)
        if match:
            return float(match.group(1))
    raise ValueError(f"set_max_fanout not found in {path}")


def liberty_default(path: Path) -> float:
    match = LIBERTY_DEFAULT.search(path.read_text())
    if match is None:
        raise ValueError(f"default_max_fanout not found in {path}")
    return float(match.group(1))


def category_counts(rows: list[dict[str, Any]]) -> dict[str, int]:
    counts: dict[str, int] = {"clock": 0, "ECO signal": 0, "signal": 0}
    for row in rows:
        counts[row["category"]] += 1
    counts["signal/ECO"] = counts["ECO signal"] + counts["signal"]
    return counts


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_dir", type=Path)
    parser.add_argument(
        "--connectivity", type=Path,
        help="optional pinned OpenDB probe JSON bound to this final ODB and slow report",
    )
    parser.add_argument(
        "--output",
        type=Path,
        help="write the read-only classification JSON here; refuses overwrite",
    )
    args = parser.parse_args()
    run_dir = args.run_dir.resolve()
    final_metrics_path = run_dir / "final/metrics.json"
    resolved_path = run_dir / "resolved.json"
    sdc_path = run_dir / "final/sdc/tt_um_chimaera.sdc"
    if not sdc_path.is_file():
        sdc_path = run_dir / "final/sdc" / f"{load_json(resolved_path)['DESIGN_NAME']}.sdc"
    stage_dir = run_dir / "12-openroad-stapostpnr"
    stage_config = load_json(stage_dir / "config.json")
    resolved = load_json(resolved_path)
    metrics = load_json(final_metrics_path)

    liberty_map = stage_config.get("CELL_LIBS")
    if not isinstance(liberty_map, dict):
        raise ValueError("12-openroad-stapostpnr/config.json has no CELL_LIBS map")
    slow_libs = liberty_map.get("nom_slow_1p08V_125C")
    if not isinstance(slow_libs, list) or not slow_libs:
        raise ValueError("slow-corner standard-cell Liberty is missing")
    liberty_path = Path(slow_libs[0])
    reports: dict[str, list[dict[str, Any]]] = {}
    report_evidence: dict[str, dict[str, Any]] = {}
    for corner in CORNERS:
        report_path = stage_dir / corner / "checks.rpt"
        rows = parse_fanout_report(report_path)
        reports[corner] = rows
        report_evidence[corner] = {
            "path": str(report_path),
            "sha256": sha256(report_path),
        }

    row_sets = {
        corner: {(row["pin"], row["limit"], row["fanout"]) for row in rows}
        for corner, rows in reports.items()
    }
    all_corner_sets_identical = len({frozenset(rows) for rows in row_sets.values()}) == 1
    reference_rows = reports[CORNERS[0]]
    connectivity_evidence = None
    if args.connectivity:
        probe = load_json(args.connectivity)
        odb = run_dir / "final/odb/tt_um_chimaera.odb"
        if probe.get("odb_sha256") != sha256(odb):
            raise ValueError("connectivity probe does not match final ODB")
        if probe.get("report_sha256") != report_evidence[CORNERS[1]]["sha256"]:
            raise ValueError("connectivity probe does not match slow checks.rpt")
        by_pin = {row["pin"]: row for row in probe["rows"]}
        if len(by_pin) != len(reference_rows) or set(by_pin) != {r["pin"] for r in reference_rows}:
            raise ValueError("connectivity probe pin set differs from current report")
        for row in reference_rows:
            physical = by_pin[row["pin"]]
            if (physical["limit"], physical["fanout"]) != (row["limit"], row["fanout"]):
                raise ValueError(f"connectivity probe report values differ: {row['pin']}")
            clock = physical["signal_type"] == "CLOCK"
            if clock != (row["category"] == "clock"):
                raise ValueError(f"prefix classification differs from ODB net type: {row['pin']}")
            row.update({key: physical[key] for key in ("master", "net", "signal_type")})
            row["classification_reason"] = "verified final ODB net signal type; ECO prefix separates signal lineage"
        connectivity_evidence = {"path": str(args.connectivity.resolve()),
                                 "sha256": sha256(args.connectivity), "odb_sha256": sha256(odb)}
    limits = sorted({row["limit"] for row in reference_rows})
    counts = category_counts(reference_rows)
    sdc_limit = parse_sdc_limit(sdc_path)
    liberty_limit = liberty_default(liberty_path)
    die_area = resolved.get("DIE_AREA")
    if die_area != EXPECTED_DIE:
        raise ValueError(f"resolved DIE_AREA is not the fixed 6x4 footprint: {die_area}")
    if resolved.get("CLOCK_PERIOD") != 20:
        raise ValueError(f"resolved CLOCK_PERIOD is not 20 ns: {resolved.get('CLOCK_PERIOD')}")

    consistency_errors: list[str] = []
    for corner in CORNERS:
        count_key = f"design__max_fanout_violation__count__corner:{corner}"
        if metrics.get(count_key) != len(reports[corner]):
            consistency_errors.append(
                f"{count_key}={metrics.get(count_key)!r} but report has {len(reports[corner])} rows"
            )
    if not all_corner_sets_identical:
        consistency_errors.append("fanout row sets differ between corners")
    if limits != [int(liberty_limit)]:
        consistency_errors.append(
            f"report limits {limits} do not match Liberty default {liberty_limit}"
        )
    if consistency_errors:
        for error in consistency_errors:
            print(f"ERROR: {error}")
        return 1

    classification = "APPLICABLE_UNRESOLVED"
    result: dict[str, Any] = {
        "run": str(run_dir),
        "design_name": resolved.get("DESIGN_NAME"),
        "corners": list(CORNERS),
        "all_corner_sets_identical": all_corner_sets_identical,
        "row_count_per_corner": len(reference_rows),
        "report_limits": limits,
        "resolved_sdc_max_fanout": sdc_limit,
        "liberty_default_max_fanout": liberty_limit,
        "classification": classification,
        "classification_basis": [
            "Every current checks.rpt row is reported at the matched Liberty default limit.",
            "The resolved SDC max-fanout constraint is a separate value (10 versus 8).",
            "No rule in the inspected pinned flow authorizes suppressing the report rows because SDC is 10.",
            "Pinned OpenSTA CheckFanoutLimits::findLimit selects the tightest SDC/Liberty limit.",
            "Pinned OpenROAD RepairDesign::repairDriver excludes clocks; this is repair scope, not an STA waiver.",
        ],
        "connectivity_evidence": connectivity_evidence,
        "counts": counts,
        "rows": reference_rows,
        "evidence": {
            "resolved": {"path": str(resolved_path), "sha256": sha256(resolved_path)},
            "sdc": {"path": str(sdc_path), "sha256": sha256(sdc_path)},
            "liberty": {"path": str(liberty_path), "sha256": sha256(liberty_path)},
            "metrics": {
                "path": str(final_metrics_path),
                "sha256": sha256(final_metrics_path),
            },
            "checks": report_evidence,
        },
        "not_done": [
            "Do not change clocks or relax constraints based on this classification alone.",
            "Do not call the 428 findings a pass; a disposition or repair is still required for full signoff.",
        ],
    }
    if args.output:
        output = args.output.resolve()
        if output.exists():
            raise FileExistsError(f"refusing to overwrite {output}")
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(result, indent=2) + "\n")

    print(f"Fanout rows per corner: {len(reference_rows)}")
    print(f"Clock findings: {counts['clock']}")
    print(f"ECO signal findings: {counts['ECO signal']}")
    print(f"Regular signal findings: {counts['signal']}")
    print(f"Signal/ECO findings: {counts['signal/ECO']}")
    print(f"Report limit: {limits[0]}; resolved SDC: {sdc_limit:g}; Liberty default: {liberty_limit:g}")
    print(f"Classification: {classification}")
    print("No clock or constraint change was made by this audit.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
