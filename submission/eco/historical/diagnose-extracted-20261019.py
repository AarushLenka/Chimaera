"""Diagnose the latest extracted electrical violations without changing P&R.

This consumes the exact final netlist, DEF, SPEF, matched liberty files and
official OpenSTA reports from the completed October 18/19 trial.  It does not
pretend to replay OpenROAD: this container has no official OpenROAD/Docker
binary, so the report values remain the authoritative replay result and that
limitation is recorded in the output.
"""

from __future__ import annotations

import datetime
import json
import re
import shutil
from collections import defaultdict
from pathlib import Path


ROOT = Path("/home/aarushlenka/GitRepos/Chimaera")
RUN = ROOT / "runs/cmos5l-load-isolation-grt-to-drt-20261018"
BASELINE = ROOT / "runs/cmos5l-single-wire-20261016"
OUT = ROOT / ".local-cmos5l/extracted-diagnosis-20261019-v2"
TOP = "tt_um_chimaera"
CORNERS = (
    "nom_fast_1p32V_m40C",
    "nom_slow_1p08V_125C",
    "nom_typ_1p20V_25C",
)
SLOW = "nom_slow_1p08V_125C"


def clean_name(value: str) -> str:
    value = value.strip()
    if value.startswith("\\"):
        value = value[1:]
        if value.endswith(" "):
            value = value[:-1]
    return value


def parse_netlist(path: Path):
    text = path.read_text(errors="replace")
    instances = {}
    net_pins = defaultdict(list)
    pattern = re.compile(
        r"(?m)^\s+(sg13cmos5l_[A-Za-z0-9_]+)\s+([^\s(]+)\s*\((.*?)\);",
        re.DOTALL,
    )
    for match in pattern.finditer(text):
        cell = match.group(1)
        instance = clean_name(match.group(2))
        pins = {}
        for pin, net in re.findall(r"\.([A-Za-z0-9_]+)\(([^)]*)\)", match.group(3)):
            net = clean_name(net)
            pins[pin] = net
            net_pins[net].append(
                {"instance": instance, "pin": pin, "cell": cell}
            )
        instances[instance] = {"cell": cell, "pins": pins}
    return instances, dict(net_pins)


def parse_liberty(path: Path):
    text = path.read_text(errors="replace")
    cells = {}
    starts = list(re.finditer(r"(?m)^  cell \(([^)]+)\) \{", text))
    for index, start in enumerate(starts):
        end = starts[index + 1].start() if index + 1 < len(starts) else len(text)
        cell_name = start.group(1)
        block = text[start.end() : end]
        pins = {}
        pin_starts = list(re.finditer(r"(?m)^    pin \(([^)]+)\) \{", block))
        for pin_index, pin_start in enumerate(pin_starts):
            pin_end = (
                pin_starts[pin_index + 1].start()
                if pin_index + 1 < len(pin_starts)
                else len(block)
            )
            pin_block = block[pin_start.end() : pin_end]
            direction = re.search(r'direction\s*:\s*"([^"]+)"', pin_block)
            capacitance = re.search(r"^\s*capacitance\s*:\s*([0-9.eE+-]+)", pin_block, re.M)
            max_cap = re.search(
                r"^\s*max_capacitance\s*:\s*([0-9.eE+-]+)", pin_block, re.M
            )
            pins[pin_start.group(1)] = {
                "direction": direction.group(1) if direction else None,
                "capacitance_pf": float(capacitance.group(1)) if capacitance else None,
                "max_capacitance_pf": float(max_cap.group(1)) if max_cap else None,
            }
        cells[cell_name] = {
            "pins": pins,
            "area_um2": _first_float(block, r"^\s*area\s*:\s*([0-9.eE+-]+)"),
        }
    default_fanout = _first_float(text, r"^\s*default_max_fanout\s*:\s*([0-9.eE+-]+)")
    return {"cells": cells, "default_max_fanout": default_fanout}


def _first_float(text: str, pattern: str):
    match = re.search(pattern, text, re.M)
    return float(match.group(1)) if match else None


def parse_def(path: Path):
    components = {}
    lines = path.read_text(errors="replace").splitlines()
    component_re = re.compile(
        r"^\s*-\s+(\S+)\s+(\S+).*?\+\s+(?:SOURCE\s+TIMING\s+\+\s+)?"
        r"(?:PLACED|FIXED)\s*\(\s*(-?\d+)\s+(-?\d+)\s*\)\s+(\S+)\s*;"
    )
    in_components = False
    in_nets = False
    current_net = None
    current_route_lines = []
    net_blocks = {}

    def finish_net():
        nonlocal current_net, current_route_lines
        if current_net is not None:
            net_blocks[current_net] = list(current_route_lines)
        current_net = None
        current_route_lines = []

    for line in lines:
        if line.startswith("COMPONENTS "):
            in_components = True
        elif in_components and line.startswith("END COMPONENTS"):
            in_components = False
        elif in_components:
            match = component_re.match(line)
            if match:
                components[clean_name(match.group(1))] = {
                    "cell": match.group(2),
                    "x_dbu": int(match.group(3)),
                    "y_dbu": int(match.group(4)),
                    "x_um": int(match.group(3)) / 1000.0,
                    "y_um": int(match.group(4)) / 1000.0,
                    "orientation": match.group(5),
                }
        if line.startswith("NETS "):
            in_nets = True
        elif in_nets and line.startswith("END NETS"):
            finish_net()
            in_nets = False
        elif in_nets and re.match(r"^\s+-\s+", line):
            finish_net()
            current_net = clean_name(line.split()[1])
            current_route_lines.append(line)
        elif in_nets and current_net is not None:
            current_route_lines.append(line)
    return components, net_blocks


def route_length_um(lines):
    total_dbu = 0
    previous = None
    for line in lines:
        if re.search(r"(?:\+\s+)?(?:ROUTED|NEW)\s+\S+", line):
            previous = None
        coords = re.findall(r"\(\s*(\*|-?\d+)\s+(\*|-?\d+)\s*\)", line)
        for x_text, y_text in coords:
            if previous is None:
                x = None if x_text == "*" else int(x_text)
                y = None if y_text == "*" else int(y_text)
                if x is not None and y is not None:
                    previous = (x, y)
                continue
            x = previous[0] if x_text == "*" else int(x_text)
            y = previous[1] if y_text == "*" else int(y_text)
            if x is not None and y is not None:
                total_dbu += abs(x - previous[0]) + abs(y - previous[1])
                previous = (x, y)
    return total_dbu / 1000.0


def parse_spef(path: Path, wanted_names: set[str]):
    name_map = {}
    with path.open(errors="replace") as stream:
        for line in stream:
            if line.startswith("*D_NET"):
                break
            match = re.match(r"^\*(\d+)\s+(.+?)\s*$", line)
            if match:
                name_map[match.group(1)] = match.group(2)
    reverse = {value: key for key, value in name_map.items()}
    wanted_ids = {reverse[name] for name in wanted_names if name in reverse}

    def decode(token):
        token = token.strip()
        if token.startswith("*"):
            value = token[1:]
            if ":" in value:
                base, suffix = value.split(":", 1)
                return f"{name_map.get(base, base)}/{suffix}"
            return name_map.get(value, value)
        return token

    nets = {}
    with path.open(errors="replace") as stream:
        lines = iter(stream)
        for line in lines:
            if not line.startswith("*D_NET"):
                continue
            fields = line.split()
            if len(fields) < 3 or fields[1][1:] not in wanted_ids:
                continue
            net_id = fields[1][1:]
            net = {
                "name": name_map.get(net_id, net_id),
                "total_cap_pf": float(fields[2]),
                "connections": [],
                "caps": [],
                "resistances_ohm": [],
                "coupling_cap_pf": 0.0,
            }
            section = None
            for body in lines:
                stripped = body.strip()
                if stripped == "*END":
                    break
                if stripped in ("*CONN", "*CAP", "*RES"):
                    section = stripped[1:]
                    continue
                if not stripped or stripped.startswith("*") and stripped not in ("*CONN", "*CAP", "*RES"):
                    continue
                parts = stripped.split()
                if section == "CONN" and len(parts) >= 5:
                    net["connections"].append(
                        {
                            "kind": parts[0],
                            "endpoint": decode(parts[1]),
                            "direction": parts[2],
                            "cell": parts[4] if parts[3] == "*D" else None,
                        }
                    )
                elif section == "CAP" and len(parts) >= 3:
                    if len(parts) == 3:
                        net["caps"].append(
                            {"node": decode(parts[1]), "cap_pf": float(parts[2]), "kind": "ground"}
                        )
                    else:
                        net["caps"].append(
                            {
                                "node": decode(parts[1]),
                                "other_node": decode(parts[2]),
                                "cap_pf": float(parts[3]),
                                "kind": "coupling",
                            }
                        )
                        net["coupling_cap_pf"] += float(parts[3])
                elif section == "RES" and len(parts) >= 4:
                    net["resistances_ohm"].append(
                        {
                            "node": decode(parts[1]),
                            "other_node": decode(parts[2]),
                            "ohm": float(parts[3]),
                        }
                    )
            connection_nodes = {item["endpoint"] for item in net["connections"]}
            net["pin_cap_pf_spef"] = sum(
                item["cap_pf"]
                for item in net["caps"]
                if item["kind"] == "ground" and item["node"] in connection_nodes
            )
            net["wire_cap_pf_spef"] = sum(
                item["cap_pf"]
                for item in net["caps"]
                if item["kind"] == "ground" and item["node"] not in connection_nodes
            )
            net["resistance_ohm"] = sum(item["ohm"] for item in net["resistances_ohm"])
            net["resistance_segments"] = len(net["resistances_ohm"])
            net["parasitic_nodes"] = len(
                {
                    item["node"]
                    for item in net["caps"]
                    if item["kind"] == "ground" and item["node"] not in connection_nodes
                }
            )
            nets[net["name"]] = net
    return nets


def parse_check_report(path: Path):
    lines = path.read_text(errors="replace").splitlines()

    def section(name, stop_names):
        try:
            start = next(i for i, line in enumerate(lines) if line.strip() == name)
        except StopIteration:
            return []
        stop = len(lines)
        for candidate in stop_names:
            try:
                stop = min(stop, next(i for i in range(start + 1, len(lines)) if lines[i].strip() == candidate))
            except StopIteration:
                pass
        return lines[start + 1 : stop]

    slew = {}
    for line in section("max slew", ("max fanout", "max capacitance")):
        match = re.match(
            r"^\s*(\S+)\s+([0-9.eE+-]+)\s+([0-9.eE+-]+)\s+(-?[0-9.eE+-]+)\s+\(VIOLATED\)",
            line,
        )
        if match:
            slew[match.group(1)] = {
                "limit_ns": float(match.group(2)),
                "slew_ns": float(match.group(3)),
                "slack_ns": float(match.group(4)),
            }
    cap = {}
    for line in section("max capacitance", ("report_parasitic_annotation",)):
        match = re.match(
            r"^\s*(\S+)\s+([0-9.eE+-]+)\s+([0-9.eE+-]+)\s+(-?[0-9.eE+-]+)\s+\(VIOLATED\)",
            line,
        )
        if match:
            cap[match.group(1)] = {
                "limit_pf": float(match.group(2)),
                "cap_pf": float(match.group(3)),
                "slack_pf": float(match.group(4)),
            }
    fanout = []
    for line in section("max fanout", ("max capacitance",)):
        if "(VIOLATED)" not in line:
            continue
        match = re.match(r"^\s*(\S+)\s+(\d+)\s+(\d+)(?:\s+(-?\d+))?\s+\(VIOLATED\)", line)
        if match:
            fanout.append(
                {
                    "pin": match.group(1),
                    "limit": int(match.group(2)),
                    "fanout": int(match.group(3)),
                    "slack": int(match.group(4)) if match.group(4) else None,
                }
            )
    return {"slew": slew, "cap": cap, "fanout": fanout}


def parse_path_observations(path: Path, wanted_pins: set[str]):
    observations = defaultdict(list)
    description_re = re.compile(r"\s[\^v]\s+(.+?)\s+\((sg13cmos5l_[^)]+)\)\s*$")
    context = {}
    for line in path.read_text(errors="replace").splitlines():
        if line.startswith("Startpoint:"):
            context["startpoint"] = line.split(":", 1)[1].strip()
        elif line.startswith("Endpoint:"):
            context["endpoint"] = line.split(":", 1)[1].strip()
        elif line.startswith("Path Type:"):
            context["path_type"] = line.split(":", 1)[1].strip()
        elif line.startswith("Path Group:"):
            context["path_group"] = line.split(":", 1)[1].strip()
        match = description_re.search(line)
        if not match:
            continue
        pin = clean_name(match.group(1))
        if pin not in wanted_pins:
            continue
        numeric = line[: match.start()].split()
        try:
            values = [float(value) for value in numeric]
        except ValueError:
            continue
        observation = {"cell": match.group(2), "line": line.strip(), **context}
        if len(values) >= 5:
            observation.update(
                {
                    "fanout": int(values[-5]),
                    "cap_pf": values[-4],
                    "slew_ns": values[-3],
                    "delay_ns": values[-2],
                    "time_ns": values[-1],
                }
            )
        elif len(values) >= 3:
            observation.update(
                {
                    "slew_ns": values[-3],
                    "delay_ns": values[-2],
                    "time_ns": values[-1],
                }
            )
        else:
            continue
        observations[pin].append(observation)
    return dict(observations)


def pin_direction(libraries, cell, pin, corner=SLOW):
    return libraries.get(corner, {}).get("cells", {}).get(cell, {}).get("pins", {}).get(pin, {}).get("direction")


def pin_library_data(libraries, cell, pin):
    result = {}
    for corner in CORNERS:
        result[corner] = libraries[corner]["cells"].get(cell, {}).get("pins", {}).get(pin, {})
    return result


def net_driver_and_sinks(net_name, net_pins, libraries):
    pins = net_pins.get(net_name, [])
    enriched = []
    for item in pins:
        direction = pin_direction(libraries, item["cell"], item["pin"])
        enriched.append({**item, "direction": direction})
    drivers = [item for item in enriched if item["direction"] in ("output", "inout")]
    sinks = [item for item in enriched if item not in drivers]
    return drivers, sinks, enriched


def endpoint_observations(pin, observations, report_values):
    result = {"pin": pin}
    if pin in report_values:
        result.update(report_values[pin])
    if pin in observations:
        result["path_report_observations"] = observations[pin]
        result["max_path_slew_ns"] = max(item["slew_ns"] for item in observations[pin] if "slew_ns" in item)
        result["latest_path_observation"] = observations[pin][-1]
    else:
        result["path_report_observations"] = []
    return result


def baseline_net_summary(net_name, baseline_net_pins, baseline_spef, libraries):
    drivers, sinks, _ = net_driver_and_sinks(net_name, baseline_net_pins, libraries)
    spef = baseline_spef.get(net_name)
    if not spef:
        return None
    return {
        "net": net_name,
        "drivers": drivers,
        "sink_count": len(sinks),
        "sinks": sinks,
        "spef_total_cap_pf": spef["total_cap_pf"],
        "spef_wire_cap_pf": spef["wire_cap_pf_spef"],
        "spef_resistance_ohm": spef["resistance_ohm"],
        "spef_resistance_segments": spef["resistance_segments"],
    }


def split_pin(pin):
    instance, pin_name = pin.rsplit("/", 1)
    return instance, pin_name


def location(components, instance):
    return components.get(instance)


def make_net_record(
    net_name,
    net_pins,
    instances,
    components,
    libraries,
    spef_nets,
    def_nets,
    path_observations,
    report_values,
    violation_pins=None,
):
    drivers, sinks, enriched = net_driver_and_sinks(net_name, net_pins, libraries)
    driver_records = []
    for driver in drivers:
        full_pin = f"{driver['instance']}/{driver['pin']}"
        driver_records.append(
            {
                **driver,
                "full_pin": full_pin,
                "location": location(components, driver["instance"]),
                "library": pin_library_data(libraries, driver["cell"], driver["pin"]),
                "path_observation": endpoint_observations(
                    full_pin, path_observations, report_values
                ),
            }
        )
    sink_records = []
    violation_pins = violation_pins or {}
    for sink in sinks:
        full_pin = f"{sink['instance']}/{sink['pin']}"
        sink_records.append(
            {
                **sink,
                "full_pin": full_pin,
                "location": location(components, sink["instance"]),
                "library": pin_library_data(libraries, sink["cell"], sink["pin"]),
                "path_observation": endpoint_observations(
                    full_pin, path_observations, violation_pins
                ),
            }
        )
    spef = spef_nets.get(net_name)
    record = {
        "net": net_name,
        "driver_count": len(driver_records),
        "drivers": driver_records,
        "sink_count": len(sink_records),
        "sinks": sink_records,
        "netlist_pin_count": len(enriched),
        "antenna_cell_count": sum(
            1 for item in enriched if item["cell"].startswith("sg13cmos5l_antennanp")
        ),
        "def_wire_length_um": route_length_um(def_nets.get(net_name, [])),
    }
    if spef:
        record["spef"] = spef
    participation = {"setup": [], "hold": []}
    seen_participation = {"setup": set(), "hold": set()}
    for pin in [item["full_pin"] for item in driver_records + sink_records]:
        for observation in path_observations.get(pin, []):
            kind = "hold" if observation.get("path_type") == "min" else "setup"
            key = (
                observation.get("startpoint"),
                observation.get("endpoint"),
                observation.get("path_group"),
            )
            if key not in seen_participation[kind]:
                seen_participation[kind].add(key)
                participation[kind].append(
                    {"pin": pin, **{k: v for k, v in observation.items() if k in ("startpoint", "endpoint", "path_group", "path_type")}}
                )
    record["path_participation"] = participation
    return record


def load_libraries(resolved):
    libraries = {}
    for corner in CORNERS:
        stdcell = Path(resolved["CELL_LIBS"][corner][0])
        libraries[corner] = parse_liberty(stdcell)
    return libraries


def path_for_corner(corner, report):
    return RUN / "12-openroad-stapostpnr" / corner / report


def build_markdown(result):
    lines = [
        "# October 19 extracted electrical diagnosis",
        "",
        f"Source run: `{result['source_run']}`",
        "",
        "This is a read-only diagnosis of the completed official extracted STA result. "
        "It does not modify the ODB, DEF, netlist, SPEF or production configuration.",
        "",
        "## Replay boundary",
        "",
        f"- Official report source: `{result['official_sta_reproduction']['report_source']}`",
        f"- Official STA replay in this container: **{result['official_sta_reproduction']['replayed_this_session']}**.",
        f"- Reason: {result['official_sta_reproduction']['reason']}",
        "- The measured values below are parsed from the pinned-flow reports and exact extracted SPEF, not approximate wire RC.",
        "",
        "## Current extracted gate counts",
        "",
        "| Corner | Setup/hold violations | Max slew | Max cap | Max fanout | Raw/filtered unannotated |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for corner in CORNERS:
        metrics = result["corner_metrics"][corner]
        lines.append(
            f"| {corner} | {metrics['setup_violations']}/{metrics['hold_violations']} | "
            f"{metrics['slew_violations']} | {metrics['cap_violations']} | "
            f"{metrics['fanout_violations']} | {metrics['raw_unannotated']}/{metrics['filtered_unannotated']} |"
        )
    lines += [
        "",
        "## Four max-cap drivers",
        "",
        "| Driver | Master | Net | Fast pF | Slow pF | Typical pF | Sink count | Wire cap pF | R Ω | DEF length µm | ECO/antenna evidence |",
        "|---|---|---|---:|---:|---:|---:|---:|---:|---:|---|",
    ]
    for item in result["cap_violations"]:
        driver = item["drivers"][0] if item["drivers"] else {}
        caps = item["corner_capacitance_pf"]
        spef = item.get("spef", {})
        evidence = []
        if any(sink["instance"].startswith("eco_load_") for sink in item["sinks"]):
            evidence.append("eco_load sinks")
        if item["antenna_cell_count"]:
            evidence.append(f"{item['antenna_cell_count']} antenna cell")
        lines.append(
            f"| `{driver.get('full_pin','?')}` | `{driver.get('cell','?')}` | `{item['net']}` | "
            f"{caps.get(CORNERS[0],{}).get('cap_pf','?')} | {caps.get(SLOW,{}).get('cap_pf','?')} | "
            f"{caps.get(CORNERS[2],{}).get('cap_pf','?')} | {item['sink_count']} | "
            f"{spef.get('wire_cap_pf_spef','?')} | {spef.get('resistance_ohm','?')} | "
            f"{item.get('def_wire_length_um','?')} | {', '.join(evidence) or 'none'} |"
        )
    lines += [
        "",
        "The four cap nets are all driven by `sg13cmos5l_buf_1`, whose matched slow "
        "library output limit is 0.300 pF. Their extracted net capacitance is "
        "dominated by distributed parasitics relative to the small library input "
        "capacitances of the sinks; the complete JSON records the sink-by-sink "
        "corner capacitances and SPEF nodes. The ECO cells and antenna cells are "
        "counted explicitly rather than being assumed to be the cause.",
        "",
        "## Slow-corner slew pins grouped by actual net",
        "",
        "| Unique net | Driver | Driver master | Violating pins | Max reported slew ns | Sink count | DEF length µm |",
        "|---|---|---|---|---:|---:|---:|",
    ]
    for item in result["slew_groups"]:
        driver = item["drivers"][0] if item["drivers"] else {}
        pins = ", ".join(f"{p['pin']}={p['slew_ns']}" for p in item["violating_pins"])
        lines.append(
            f"| `{item['net']}` | `{driver.get('full_pin','?')}` | `{driver.get('cell','?')}` | "
            f"{pins} | {item['max_slew_ns']} | {item['sink_count']} | {item.get('def_wire_length_um','?')} |"
        )
    lines += [
        "",
        f"The 25 slow-corner pins collapse to **{result['unique_slew_net_count']} actual nets**. "
        "The repeated-pin groups are preserved in JSON; they are not counted as 25 independent driver repairs.",
        "",
        "## Fanout audit",
        "",
        f"The detailed reports contain {result['fanout_summary']['count']} max-fanout violations in every corner: "
        f"{result['fanout_summary']['clock_count']} classified as clock-tree pins and "
        f"{result['fanout_summary']['signal_count']} as signal/ECO pins by instance naming. "
        f"Every parsed report row uses limit {result['fanout_summary']['report_limits']}; the resolved SDC writes "
        f"`set_max_fanout {result['fanout_summary']['resolved_constraint']:.1f} [current_design]`, while the matched liberty declares "
        f"`default_max_fanout {result['fanout_summary']['liberty_default']:.1f}`. "
        "The post-PNR report therefore must be treated as an applicable additional electrical check; its clock examples are not a reason to rebuild the protected clock tree blindly.",
        "",
        "Top examples:",
        "",
        "| Pin | Limit | Fanout | Class | Net | Master |",
        "|---|---:|---:|---|---|---|",
    ]
    for row in result["fanout_summary"]["examples"]:
        lines.append(
            f"| `{row['pin']}` | {row['limit']} | {row['fanout']} | {row['class']} | `{row.get('net','?')}` | `{row.get('cell','?')}` |"
        )
    lines += [
        "",
        "## Library facts and repair implication",
        "",
        "| Master | Slow output max cap pF | Slow input cap pF | Area µm² |",
        "|---|---:|---:|---:|",
    ]
    for row in result["library_candidates"]:
        lines.append(
            f"| `{row['cell']}` | {row.get('output_max_cap_pf','?')} | {row.get('input_cap_pf','?')} | {row.get('area_um2','?')} |"
        )
    lines += [
        "",
        "The measured candidate direction is to investigate sizing/placement or "
        "wire partitioning on the actual `BUF_1` drivers, not to change RTL or "
        "relax constraints. A `BUF_2`/`BUF_4` replacement is only a candidate: it "
        "must be placed legally, preserve the dedicated hold protection, and be "
        "rerouted and re-extracted at all corners before acceptance. No repair "
        "trial was launched by this diagnosis because the official OpenROAD "
        "runtime is unavailable in the current container.",
        "",
        "## Output files",
        "",
        "- `diagnosis.json` contains the complete per-net, per-sink, per-corner and fanout data.",
        "- `diagnosis.md` is this review-oriented summary.",
    ]
    return "\n".join(lines) + "\n"


def main():
    resolved = json.loads((RUN / "resolved.json").read_text())
    libraries = load_libraries(resolved)
    instances, net_pins = parse_netlist(RUN / "final/nl/tt_um_chimaera.nl.v")
    components, def_nets = parse_def(RUN / "final/def/tt_um_chimaera.def")

    checks = {
        corner: parse_check_report(path_for_corner(corner, "checks.rpt"))
        for corner in CORNERS
    }
    cap_pins = sorted({pin for report in checks.values() for pin in report["cap"]})
    slew_pins = sorted(checks[SLOW]["slew"])

    def net_for_pin(full_pin):
        instance, pin = split_pin(full_pin)
        return instances.get(instance, {}).get("pins", {}).get(pin)

    cap_nets = sorted({net_for_pin(pin) for pin in cap_pins if net_for_pin(pin)})
    slew_net_names = sorted({net_for_pin(pin) for pin in slew_pins if net_for_pin(pin)})
    wanted_nets = set(cap_nets) | set(slew_net_names)
    current_spef = parse_spef(RUN / "final/spef/nom/tt_um_chimaera.nom.spef", wanted_nets)

    baseline_spef = {}
    baseline_net_pins = {}
    if (BASELINE / "final/nl/tt_um_chimaera.nl.v").is_file():
        _, baseline_net_pins = parse_netlist(BASELINE / "final/nl/tt_um_chimaera.nl.v")
        baseline_spef = parse_spef(
            BASELINE / "final/spef/nom/tt_um_chimaera.nom.spef", wanted_nets
        )

    all_driver_pins = set(cap_pins)
    for net in wanted_nets:
        drivers, _, _ = net_driver_and_sinks(net, net_pins, libraries)
        all_driver_pins.update(f"{item['instance']}/{item['pin']}" for item in drivers)
    path_pins = all_driver_pins | set(slew_pins)
    path_observations = parse_path_observations(
        path_for_corner(SLOW, "max.rpt"), path_pins
    )
    for pin, values in parse_path_observations(
        path_for_corner(CORNERS[0], "min.rpt"), path_pins
    ).items():
        path_observations.setdefault(pin, []).extend(values)

    def first_path(path):
        values = {}
        for line in path.read_text(errors="replace").splitlines():
            for key in ("Startpoint", "Endpoint", "Path Type", "Path Group"):
                prefix = key + ":"
                if line.startswith(prefix):
                    values[key.lower().replace(" ", "_")] = line.split(":", 1)[1].strip()
        return values

    cap_violations = []
    for pin in cap_pins:
        net = net_for_pin(pin)
        record = make_net_record(
            net,
            net_pins,
            instances,
            components,
            libraries,
            current_spef,
            def_nets,
            path_observations,
            checks[SLOW]["cap"],
        )
        record["violating_driver_pin"] = pin
        record["corner_capacitance_pf"] = {
            corner: checks[corner]["cap"].get(pin, {}) for corner in CORNERS
        }
        record["baseline"] = baseline_net_summary(
            net, baseline_net_pins, baseline_spef, libraries
        )
        cap_violations.append(record)

    slew_groups = []
    for net in slew_net_names:
        violating = [
            {"pin": pin, **checks[SLOW]["slew"][pin]}
            for pin in slew_pins
            if net_for_pin(pin) == net
        ]
        record = make_net_record(
            net,
            net_pins,
            instances,
            components,
            libraries,
            current_spef,
            def_nets,
            path_observations,
            checks[SLOW]["slew"],
            checks[SLOW]["slew"],
        )
        record["violating_pins"] = violating
        record["max_slew_ns"] = max(item["slew_ns"] for item in violating)
        record["baseline"] = baseline_net_summary(
            net, baseline_net_pins, baseline_spef, libraries
        )
        slew_groups.append(record)

    fanout_rows = checks[SLOW]["fanout"]
    fanout_records = []
    for row in fanout_rows:
        instance, pin = split_pin(row["pin"])
        net = instances.get(instance, {}).get("pins", {}).get(pin)
        drivers, sinks, _ = net_driver_and_sinks(net, net_pins, libraries) if net else ([], [], [])
        fanout_records.append(
            {
                **row,
                "class": "clock" if instance.startswith("clkbuf_") else "signal",
                "net": net,
                "cell": instances.get(instance, {}).get("cell"),
                "location": location(components, instance),
                "netlist_sink_count": len(sinks),
                "net_drivers": drivers,
                "spef": current_spef.get(net),
            }
        )

    fanout_sets = {
        corner: {(row["pin"], row["fanout"], row["limit"]) for row in checks[corner]["fanout"]}
        for corner in CORNERS
    }
    report_limits = sorted({row["limit"] for row in fanout_rows})
    buf_cells = [
        cell
        for cell in sorted(libraries[SLOW]["cells"])
        if re.fullmatch(r"sg13cmos5l_buf_(1|2|4|8|16)", cell)
    ]
    library_candidates = []
    for cell in buf_cells:
        pins = libraries[SLOW]["cells"][cell]["pins"]
        output = next((data for data in pins.values() if data.get("direction") == "output"), {})
        input_pin = pins.get("A", {})
        library_candidates.append(
            {
                "cell": cell,
                "output_max_cap_pf": output.get("max_capacitance_pf"),
                "input_cap_pf": input_pin.get("capacitance_pf"),
                "area_um2": libraries[SLOW]["cells"][cell].get("area_um2"),
            }
        )

    metrics = json.loads((RUN / "final/metrics.json").read_text())
    corner_metrics = {}
    for corner in CORNERS:
        corner_metrics[corner] = {
            "setup_violations": metrics.get(f"timing__setup_vio__count__corner:{corner}"),
            "hold_violations": metrics.get(f"timing__hold_vio__count__corner:{corner}"),
            "slew_violations": len(checks[corner]["slew"]),
            "cap_violations": len(checks[corner]["cap"]),
            "fanout_violations": len(checks[corner]["fanout"]),
            "raw_unannotated": metrics.get(f"timing__unannotated_net__count__corner:{corner}"),
            "filtered_unannotated": metrics.get(
                f"timing__unannotated_net_filtered__count__corner:{corner}"
            ),
        }

    tools = {name: shutil.which(name) for name in ("docker", "openroad", "sta")}
    result = {
        "generated_at": datetime.datetime.now().astimezone().isoformat(),
        "source_run": str(RUN.relative_to(ROOT)),
        "source_artifacts": {
            "final_odb": str((RUN / "final/odb/tt_um_chimaera.odb").relative_to(ROOT)),
            "final_def": str((RUN / "final/def/tt_um_chimaera.def").relative_to(ROOT)),
            "final_netlist": str((RUN / "final/nl/tt_um_chimaera.nl.v").relative_to(ROOT)),
            "final_spef": str((RUN / "final/spef/nom/tt_um_chimaera.nom.spef").relative_to(ROOT)),
            "resolved": str((RUN / "resolved.json").relative_to(ROOT)),
            "slow_checks": str(path_for_corner(SLOW, "checks.rpt").relative_to(ROOT)),
            "slow_max_path_report": str(path_for_corner(SLOW, "max.rpt").relative_to(ROOT)),
        },
        "official_sta_reproduction": {
            "replayed_this_session": False,
            "report_source": str((RUN / "12-openroad-stapostpnr/COMMANDS").relative_to(ROOT)),
            "reason": f"official executables unavailable: {tools}; existing pinned-flow report and SPEF evidence were used",
            "tools_observed": tools,
        },
        "worst_reported_paths": {
            "slow_setup_report_header": first_path(path_for_corner(SLOW, "max.rpt")),
            "fast_hold_report_header": first_path(path_for_corner(CORNERS[0], "min.rpt")),
        },
        "config_facts": {
            "CLOCK_PERIOD": resolved["CLOCK_PERIOD"],
            "DIE_AREA": resolved["DIE_AREA"],
            "MAX_FANOUT_CONSTRAINT": resolved["MAX_FANOUT_CONSTRAINT"],
            "MAX_CAPACITANCE_CONSTRAINT": resolved["MAX_CAPACITANCE_CONSTRAINT"],
            "MAX_TRANSITION_CONSTRAINT": resolved["MAX_TRANSITION_CONSTRAINT"],
            "PNR_CORNERS": resolved["PNR_CORNERS"],
            "timing_violation_corners": {
                key: resolved[key]
                for key in (
                    "SETUP_VIOLATION_CORNERS",
                    "HOLD_VIOLATION_CORNERS",
                    "MAX_SLEW_VIOLATION_CORNERS",
                    "MAX_CAP_VIOLATION_CORNERS",
                )
            },
        },
        "corner_metrics": corner_metrics,
        "cap_violations": cap_violations,
        "slew_groups": slew_groups,
        "unique_slew_net_count": len(slew_groups),
        "slew_pin_count": len(slew_pins),
        "fanout_summary": {
            "count": len(fanout_records),
            "clock_count": sum(item["class"] == "clock" for item in fanout_records),
            "signal_count": sum(item["class"] == "signal" for item in fanout_records),
            "report_limits": report_limits,
            "resolved_constraint": resolved["MAX_FANOUT_CONSTRAINT"],
            "liberty_default": libraries[SLOW]["default_max_fanout"],
            "all_corner_sets_identical": len({frozenset(value) for value in fanout_sets.values()}) == 1,
            "examples": sorted(
                fanout_records,
                key=lambda item: (-item["fanout"], item["class"], item["pin"]),
            )[:20],
            "all_rows": fanout_records,
        },
        "library_candidates": library_candidates,
        "checks_sets": {
            "cap_pins_by_corner": {corner: sorted(checks[corner]["cap"]) for corner in CORNERS},
            "slew_pins_by_corner": {corner: sorted(checks[corner]["slew"]) for corner in CORNERS},
            "fanout_sets_identical": len({frozenset(value) for value in fanout_sets.values()}) == 1,
        },
    }

    OUT.mkdir(exist_ok=False)
    (OUT / "diagnosis.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    (OUT / "diagnosis.md").write_text(build_markdown(result))
    print(
        json.dumps(
            {
                "output": str(OUT),
                "cap_nets": cap_nets,
                "slew_pins": len(slew_pins),
                "unique_slew_nets": len(slew_groups),
                "fanout_rows": len(fanout_records),
                "official_replay": result["official_sta_reproduction"],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
