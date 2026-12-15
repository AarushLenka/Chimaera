#!/usr/bin/env python3
"""Strict accept/reject gate for an 8x4 LibreLane run.

Compares a run's final/metrics.json against the shipped baseline (g4-eco4)
and fails on: any cap row, any slew row, any setup/hold violation, any
unclear DRC/LVS check, a fanout row not covered by the organizer record,
or a timing margin worse than the baseline by more than 25 ps.

Usage: gate-run.py <run-dir> [baseline-run-dir] [disposition.json]
                   [--accept-setup-drop=<reason>]
Exit 0 = PASS (shippable), 1 = FAIL, 2 = not finished.

--accept-setup-drop records an explicit user decision that allows a setup
margin lower than the baseline (still positive). The reason is written to
gate-result.json.
"""
import json
import os
import re
import sys

CORNERS = ["nom_fast_1p32V_m40C", "nom_typ_1p20V_25C", "nom_slow_1p08V_125C"]

# Flow check lines that must be present for a clean signoff.
CLEAR_LINES = [
    ("route DRC", "Check for Routing DRC errors clear."),
    ("Magic DRC", "Check for Magic DRC errors clear."),
    ("KLayout DRC", "Check for KLayout DRC errors clear."),
    ("LVS", "Check for LVS errors clear."),
    ("setup", "No setup violations found"),
    ("hold", "No hold violations found"),
    ("max slew", "No max slew violations found"),
    ("max cap", "No max cap violations found"),
]


def load_metrics(run):
    p = os.path.join(run, "final", "metrics.json")
    if not os.path.exists(p):
        return None
    with open(p) as f:
        return json.load(f)


def worst(m, key):
    vals = [v for k, v in m.items() if k.startswith(key + "__corner:")]
    return min(vals) if vals else m.get(key)


def per_corner(m, key):
    return {k.split(":", 1)[1]: v for k, v in m.items()
            if k.startswith(key + "__corner:")}


def flow_log(run):
    p = os.path.join(run, "flow.log")
    if not os.path.exists(p):
        return ""
    with open(p, errors="replace") as f:
        return f.read()


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    accept_reason = None
    for a in sys.argv[1:]:
        if a.startswith("--accept-setup-drop="):
            accept_reason = a.split("=", 1)[1]
    if not args:
        print(__doc__)
        return 2
    run = os.path.abspath(args[0])
    baseline = args[1] if len(args) > 1 else os.path.join(
        os.path.dirname(run), "g4-eco4")
    disp_path = args[2] if len(args) > 2 else os.path.join(
        os.path.dirname(run), "..", "..", "..",
        "submission", "evidence", "organizer-disposition.json")

    m = load_metrics(run)
    if m is None:
        print(f"NOT FINISHED: no {run}/final/metrics.json")
        return 2
    b = load_metrics(baseline) or {}

    fails, warns, rows, accepted = [], [], [], []

    # 1. Rows that must be exactly zero.
    for key, label in [("design__max_cap_violation__count", "max capacitance"),
                       ("design__max_slew_violation__count", "max slew"),
                       ("design__violations", "design violations"),
                       ("route__antenna_violation__count", "antenna"),
                       ("design__power_grid_violation__count", "power grid")]:
        v = m.get(key)
        if v is None:
            warns.append(f"{label}: metric missing ({key})")
            continue
        rows.append(f"{label:22s} {v:>6}  {'OK' if v == 0 else 'FAIL'}")
        if v != 0:
            fails.append(f"{label} = {v} (must be 0)")

    # 2. Fanout: allowed only if every corner count matches the organizer
    #    record, and the count must not be worse than the baseline.
    fan = per_corner(m, "design__max_fanout_violation__count")
    base_fan = per_corner(b, "design__max_fanout_violation__count")
    fan_max = max(fan.values()) if fan else m.get(
        "design__max_fanout_violation__count", 0)
    rows.append(f"{'max fanout':22s} {fan_max:>6}")
    if fan_max > 0:
        if not os.path.exists(disp_path):
            fails.append(f"fanout = {fan_max} but no organizer record at "
                         f"{disp_path}")
        else:
            rec = json.load(open(disp_path))
            ok = rec.get("tiles") == "8x4" and all(
                v <= rec.get("counts", {}).get(c, -1) for c, v in fan.items())
            rows.append(f"{'  organizer record':22s} "
                        f"{'COVERED' if ok else 'NOT COVERED'}")
            if not ok:
                fails.append(
                    f"organizer record counts {rec.get('counts')} do not "
                    f"cover run counts {fan}")
        if base_fan and fan_max > max(base_fan.values()):
            fails.append(f"fanout rose {max(base_fan.values())} -> {fan_max}")

    # 3. Timing, corner by corner: positive, and no more than 25 ps worse
    #    than the baseline at that same corner.
    for axis in ("timing__setup__ws", "timing__hold__ws"):
        now = per_corner(m, axis)
        base = per_corner(b, axis)
        if not now:
            fails.append(f"{axis}: missing")
            continue
        for corner in sorted(now):
            w = now[corner]
            bw = base.get(corner)
            tag = f"{axis.split('__')[1]} {corner}"
            if w <= 0:
                fails.append(f"{tag} = {w:.6f} ns (not positive)")
            if bw is not None:
                drop = bw - w
                if drop > 0.025:
                    if axis == "timing__setup__ws" and accept_reason:
                        accepted.append(f"{tag} -{drop*1000:.0f} ps: "
                                        f"{accept_reason}")
                    else:
                        fails.append(f"{tag} regressed {drop*1000:.0f} ps "
                                     f"({bw:.6f} -> {w:.6f} ns)")
                rows.append(f"{tag:22s} {w:>10.6f} ns  (base {bw:.6f}, "
                            f"delta {(w-bw)*1000:+.0f} ps)")
            else:
                rows.append(f"{tag:22s} {w:>10.6f} ns")

    # 4. Flow signoff lines must all be present in flow.log.
    log = flow_log(run)
    missing = [label for label, text in CLEAR_LINES if text not in log]
    rows.append(f"{'flow checks clear':22s} "
                f"{'ALL' if not missing else 'MISSING: ' + ', '.join(missing)}")
    if missing:
        fails.append("flow check lines missing from flow.log: "
                     + ", ".join(missing))

    area = m.get("design__die__area")
    if area:
        rows.append(f"{'die area (um^2)':22s} {area:>10.1f}")

    print(f"run:      {run}")
    print(f"baseline: {baseline}")
    print()
    for r in rows:
        print("  " + r)
    print()
    for w in warns:
        print(f"  WARN {w}")
    for a in accepted:
        print(f"  ACCEPTED {a}")
    for f in fails:
        print(f"  FAIL {f}")
    verdict = "PASS" if not fails else "FAIL"
    print(f"\nGATE: {verdict}")

    out = os.path.join(run, "gate-result.json")
    with open(out, "w") as f:
        json.dump({"run": run, "baseline": baseline, "verdict": verdict,
                   "fails": fails, "warns": warns,
                   "accepted_regressions": accepted, "rows": rows,
                   "fanout_per_corner": fan}, f, indent=2)
    print(f"wrote {out}")
    return 0 if verdict == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
