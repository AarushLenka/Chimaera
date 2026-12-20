"""Static checker and deterministic Phase 5 host-object compiler."""

from __future__ import annotations

import binascii
import base64
import hashlib
import json
import re
import struct
from dataclasses import dataclass
from typing import Any, Mapping

from .ast import Action, Duration, Expr, Program, Protocol, State
from .backend import PackedProgram, PackingError, pack_program
from .errors import CompileError
from .parser import parse


_PIN_MODES = {"input", "output", "open_drain", "bidirectional"}
_EVENT_KINDS = {
    "none": 0,
    "rise": 1,
    "fall": 2,
    "level": 3,
    "rise_while_level": 4,
    "fall_while_level": 5,
}
_PHYSICAL_PIN = re.compile(r"^uio(?:\[(?P<bracket>[0-7])\]|(?P<plain>[0-7]))$")
_OBJECT_MAGIC = b"CHOBJ\x00\x01"


@dataclass(frozen=True)
class Compilation:
    """All artifacts produced by the Phase 5 compiler front end.

    ``object_bytes`` is a versioned host-side intermediate object. It is
    retains the inspectable host representation while ``packed_program`` carries
    the accepted 32 x 128-bit chip-loader ABI when all features are lowerable.
    """

    ir: dict[str, Any]
    manifest: dict[str, Any]
    object_bytes: bytes
    state_diagram: str
    waveform_expectation: str
    randomized_test: str
    packed_program: PackedProgram | None

    def manifest_json(self) -> str:
        return json.dumps(self.manifest, indent=2, sort_keys=True) + "\n"


@dataclass(frozen=True)
class HostObject:
    """A CRC-checked host IR object loaded from ``.chobj`` bytes."""

    ir: dict[str, Any]
    object_bytes: bytes


def load_host_object(data: bytes) -> HostObject:
    """Validate and decode a ``chimaera-host-ir-v1`` object."""

    header_size = len(_OBJECT_MAGIC) + 4
    if len(data) < header_size + 4 or not data.startswith(_OBJECT_MAGIC):
        raise CompileError("invalid Chimaera host-object magic or truncated header")
    payload_size = struct.unpack(">I", data[len(_OBJECT_MAGIC):header_size])[0]
    expected_size = header_size + payload_size + 4
    if len(data) != expected_size:
        raise CompileError(
            f"host-object length mismatch: header declares {payload_size} payload bytes"
        )
    payload = data[header_size:header_size + payload_size]
    stored_crc = struct.unpack(">I", data[-4:])[0]
    actual_crc = binascii.crc32(payload) & 0xFFFFFFFF
    if actual_crc != stored_crc:
        raise CompileError(
            f"host-object CRC mismatch: stored {stored_crc:08x}, calculated {actual_crc:08x}"
        )
    try:
        ir = json.loads(payload.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise CompileError(f"invalid host-object JSON payload: {error}") from error
    if not isinstance(ir, dict) or ir.get("format") != "chimaera-host-ir-v1":
        raise CompileError("unsupported Chimaera host-object format")
    return HostObject(ir, bytes(data))


def _error(location: Any, message: str) -> CompileError:
    return CompileError(f"{location.format()}: {message}")


def _physical_pin(binding: str, location: Any) -> tuple[str, int]:
    match = _PHYSICAL_PIN.fullmatch(binding)
    if match is None:
        raise _error(location, f"invalid binding {binding!r}; expected uio[0] through uio[7]")
    index = int(match.group("bracket") or match.group("plain"))
    return f"uio[{index}]", index


def _duration_cycles(duration: Duration, clock_hz: int) -> int:
    if duration.value <= 0:
        raise _error(duration.location, "duration must be greater than zero")
    if duration.unit in {"cycle", "cycles"}:
        cycles = duration.value
    elif duration.unit == "ns":
        cycles = (duration.value * clock_hz + 999_999_999) // 1_000_000_000
    elif duration.unit == "us":
        cycles = (duration.value * clock_hz + 999_999) // 1_000_000
    else:  # Parser already constrains the unit; retain a defensive check.
        raise _error(duration.location, f"unsupported duration unit {duration.unit!r}")
    if cycles > 0xFFFF:
        raise _error(duration.location, f"duration resolves to {cycles} cycles, exceeding the 16-bit timer")
    return cycles


def _pin_guard(expr: Expr, pins: Mapping[str, int], location: Any) -> tuple[int, int]:
    """Lower a conjunction of ``pin == 0/1`` terms to mask/value fields."""

    if expr.kind == "binary" and expr.value == "&&":
        left_mask, left_value = _pin_guard(expr.left, pins, location)  # type: ignore[arg-type]
        right_mask, right_value = _pin_guard(expr.right, pins, location)  # type: ignore[arg-type]
        overlap = left_mask & right_mask
        if ((left_value ^ right_value) & overlap) != 0:
            raise _error(location, "event guard contains contradictory pin levels")
        return left_mask | right_mask, left_value | right_value
    if expr.kind == "binary" and expr.value == "==":
        left = expr.left
        right = expr.right
        if left is not None and right is not None:
            if left.kind == "name" and right.kind == "number":
                name, value = str(left.value), int(right.value)
            elif right.kind == "name" and left.kind == "number":
                name, value = str(right.value), int(left.value)
            else:
                name, value = "", -1
            if name in pins and value in {0, 1}:
                mask = 1 << pins[name]
                return mask, mask if value else 0
    raise _error(location, "an event guard must be pin == 0/1 terms joined with &&")


def _expr_dict(expr: Expr | None) -> dict[str, Any] | None:
    return None if expr is None else expr.to_dict()


def _check_expr_names(expr: Expr, allowed: set[str], location: Any) -> None:
    unknown = sorted(expr.names() - allowed)
    if unknown:
        raise _error(location, f"unknown name(s) in condition: {', '.join(unknown)}")


def _autonomous_cycle(states, *, include_timeouts):
    """Return a cycle witness in the graph with all external edges removed."""
    visiting, done = set(), set()

    def search(index):
        if index in visiting:
            return index
        if index in done:
            return None
        visiting.add(index)
        row = states[index]
        targets = []
        if row["event_kind_name"] == "level":
            targets.extend(item["target"] for item in row["successors"])
            if all(item["condition"] is not None for item in row["successors"]):
                targets.append(index)
        if include_timeouts and row["timeout_target"] is not None:
            targets.append(row["timeout_target"])
        for target in targets:
            witness = search(target)
            if witness is not None:
                return witness
        visiting.remove(index)
        done.add(index)
        return None

    for row in states:
        witness = search(row["id"])
        if witness is not None:
            return witness
    return None


def _compile_protocol(
    protocol: Protocol,
    clock_hz: int,
    bindings: Mapping[str, str],
) -> tuple[dict[str, Any], set[str], set[str]]:
    if not protocol.pins:
        raise _error(protocol.location, f"protocol {protocol.name!r} declares no pins")
    if not protocol.states:
        raise _error(protocol.location, f"protocol {protocol.name!r} declares no states")

    pin_declarations: dict[str, Any] = {}
    pin_indexes: dict[str, int] = {}
    normalized_bindings: dict[str, str] = {}
    roles_by_binding: dict[str, str] = {}
    output_bindings: set[str] = set()
    open_drain_bindings: set[str] = set()
    for pin in protocol.pins:
        if pin.name in pin_declarations:
            raise _error(pin.location, f"duplicate pin role {pin.name!r}")
        if pin.mode not in _PIN_MODES:
            raise _error(pin.location, f"invalid pin mode {pin.mode!r}")
        qualified = f"{protocol.name}.{pin.name}"
        if qualified not in bindings:
            raise _error(pin.location, f"missing physical binding for {qualified}")
        normalized, index = _physical_pin(bindings[qualified], pin.location)
        if normalized in roles_by_binding:
            raise _error(
                pin.location,
                f"pin roles {roles_by_binding[normalized]!r} and {pin.name!r} both bind {normalized}",
            )
        roles_by_binding[normalized] = pin.name
        pin_declarations[pin.name] = pin
        pin_indexes[pin.name] = index
        normalized_bindings[pin.name] = normalized
        if pin.mode in {"output", "open_drain", "bidirectional"}:
            output_bindings.add(normalized)
        if pin.mode == "open_drain":
            open_drain_bindings.add(normalized)

    state_names: dict[str, int] = {}
    for state in protocol.states:
        if state.name in state_names:
            raise _error(state.location, f"duplicate state {state.name!r}")
        state_names[state.name] = len(state_names)
    if len(state_names) > 128:
        raise _error(protocol.location, "a protocol may contain at most 128 states")

    variables = {
        action.variable
        for state in protocol.states
        for action in state.actions
        if action.variable is not None and action.kind in {"sample", "count"}
    }
    samples = {a.variable for s in protocol.states for a in s.actions if a.kind == "sample"}
    condition_names = set(pin_declarations) | variables | {"transaction_count"}
    descriptors: list[dict[str, Any]] = []

    for state in protocol.states:
        if state.event is None and state.timeout is None:
            raise _error(
                state.location,
                "state has neither an external event nor a bounded timeout; this could busy-loop forever",
            )
        if state.event is not None and state.event.pin not in pin_declarations:
            raise _error(state.event.location, f"unknown event pin {state.event.pin!r}")

        event_kind = "none"
        event_mask = 0
        event_value = 0
        level_mask = 0
        level_value = 0
        if state.event is not None:
            event_kind = state.event.kind
            pin_index = pin_indexes[state.event.pin or ""]
            event_mask = 1 << pin_index
            if state.event.kind == "level":
                event_value = event_mask if state.event.value else 0
            if state.event_guard is not None:
                if state.event.kind not in {"rise", "fall"}:
                    raise _error(state.event.location, "only rise/fall events may have an inline level guard")
                level_mask, level_value = _pin_guard(
                    state.event_guard,
                    pin_indexes,
                    state.event.location,
                )
                event_kind = f"{state.event.kind}_while_level"

        sample_mask = 0
        action_mask = 0
        action_value = 0
        oe_mask = 0
        oe_value = 0
        action_ir: list[dict[str, Any]] = []
        touched_pins: set[str] = set()
        serial = [a for a in state.actions if a.kind == "shift_out"]
        if serial:
            out = serial[0]
            if samples != {out.variable}:
                raise _error(out.location, "shift_out requires one named sampled byte")
            if len(serial) != 1 or any(a.kind not in {"count", "shift_out"} for a in state.actions):
                raise _error(out.location, "shift_out requires an exclusive pin action and no sample or reset")
        for action in state.actions:
            if action.kind == "count":
                action_ir.append({"kind": "count", "variable": action.variable})
                continue
            if action.kind == "reset":
                if action.variable not in variables:
                    raise _error(action.location, f"cannot reset unknown variable {action.variable!r}")
                action_ir.append({"kind": "reset", "variable": action.variable})
                continue
            if action.pin not in pin_declarations:
                raise _error(action.location, f"unknown action pin {action.pin!r}")
            pin = pin_declarations[action.pin or ""]
            mask = 1 << pin_indexes[pin.name]
            if action.kind == "sample":
                sample_mask |= mask
                action_ir.append(
                    {"kind": "sample", "pin": pin.name, "variable": action.variable}
                )
                continue
            if pin.name in touched_pins:
                raise _error(action.location, f"multiple drive actions for pin {pin.name!r} in one state")
            touched_pins.add(pin.name)
            if pin.mode == "input":
                raise _error(action.location, f"input pin {pin.name!r} cannot be driven")
            action_mask |= mask
            oe_mask |= mask
            if action.kind == "shift_out":
                if pin.mode != "output":
                    raise _error(action.location, "shift_out requires a push-pull output")
                oe_value |= mask
                action_ir.append({"kind": "shift_out", "pin": pin.name, "variable": action.variable})
            elif action.kind == "release":
                oe_value &= ~mask
                action_ir.append({"kind": "release", "pin": pin.name})
            elif action.kind == "drive":
                oe_value |= mask
                if action.value == "high":
                    if pin.mode == "open_drain":
                        raise _error(
                            action.location,
                            f"open-drain pin {pin.name!r} may never be actively driven high",
                        )
                    action_value |= mask
                action_ir.append({"kind": "drive", "pin": pin.name, "value": action.value})
            else:
                raise _error(action.location, f"unsupported action {action.kind!r}")

        if state.event_target is not None and state.transitions:
            raise _error(state.location, "inline event successor cannot be combined with when/goto transitions")
        successors: list[dict[str, Any]] = []
        unconditional_seen = False
        for transition in state.transitions:
            if transition.target not in state_names:
                raise _error(transition.location, f"unknown successor state {transition.target!r}")
            if unconditional_seen:
                raise _error(transition.location, "no transition may follow an unconditional goto")
            if transition.condition is None:
                unconditional_seen = True
            else:
                _check_expr_names(transition.condition, condition_names, transition.location)
            successors.append(
                {
                    "target": state_names[transition.target],
                    "target_name": transition.target,
                    "condition": _expr_dict(transition.condition),
                }
            )
        if state.event_target is not None:
            if state.event_target not in state_names:
                raise _error(state.location, f"unknown event successor state {state.event_target!r}")
            successors.append(
                {
                    "target": state_names[state.event_target],
                    "target_name": state.event_target,
                    "condition": None,
                }
            )

        timeout_cycles = 0
        timeout_target: int | None = None
        timeout_target_name: str | None = None
        if state.timeout is not None:
            if state.timeout.target not in state_names:
                raise _error(state.timeout.location, f"unknown timeout state {state.timeout.target!r}")
            timeout_cycles = _duration_cycles(state.timeout.duration, clock_hz)
            timeout_target = state_names[state.timeout.target]
            timeout_target_name = state.timeout.target

        descriptors.append(
            {
                "id": state_names[state.name],
                "name": state.name,
                "event_kind": _EVENT_KINDS[event_kind],
                "event_kind_name": event_kind,
                "event_mask": event_mask,
                "event_value": event_value,
                "level_mask": level_mask,
                "level_value": level_value,
                "timeout_cycles": timeout_cycles,
                "timeout_target": timeout_target,
                "timeout_target_name": timeout_target_name,
                "sample_mask": sample_mask,
                "action_mask": action_mask,
                "action_value": action_value,
                "oe_mask": oe_mask,
                "oe_value": oe_value,
                "actions": action_ir,
                "successors": successors,
            }
        )

    # Reject cycles composed entirely of level events, including a possible
    # fall-through back to this state. Predicates need not be mutually exclusive.
    cycle = _autonomous_cycle(descriptors, include_timeouts=False)
    if cycle is not None:
        raise _error(
            protocol.states[cycle].location,
            f"level-sensitive path can busy-loop through state {descriptors[cycle]['name']!r}",
        )

    return (
        {
            "name": protocol.name,
            "entry_state": 0,
            "pins": [
                {
                    "name": pin.name,
                    "mode": pin.mode,
                    "binding": normalized_bindings[pin.name],
                    "index": pin_indexes[pin.name],
                }
                for pin in protocol.pins
            ],
            "states": descriptors,
        },
        output_bindings,
        open_drain_bindings,
    )


def _validate_mutations(
    program: Program,
    protocols: Mapping[str, Protocol],
    bindings: Mapping[str, str],
) -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = []
    for mutation in program.mutations:
        if mutation.protocol not in protocols:
            raise _error(mutation.location, f"mutation targets unknown protocol {mutation.protocol!r}")
        protocol = protocols[mutation.protocol]
        pins = {pin.name for pin in protocol.pins}
        variables = {
            action.variable
            for state in protocol.states
            for action in state.actions
            if action.variable is not None
        }
        _check_expr_names(
            mutation.condition,
            pins | variables | {"transaction_count"},
            mutation.location,
        )
        if mutation.effect.pin is not None and mutation.effect.pin not in pins:
            raise _error(mutation.effect.location, f"unknown mutation pin {mutation.effect.pin!r}")
        if mutation.effect.kind in {"hold_low", "duplicate_edge", "late_release"}:
            pin = next(pin for pin in protocol.pins if pin.name == mutation.effect.pin)
            if pin.mode not in {"output", "open_drain", "bidirectional"}:
                raise _error(
                    mutation.effect.location,
                    f"{mutation.effect.kind} requires an output-capable pin",
                )
        if mutation.effect.variable is not None and mutation.effect.variable not in variables:
            raise _error(
                mutation.effect.location,
                f"unknown mutation variable {mutation.effect.variable!r}",
            )
        if mutation.effect.amount is not None and not 1 <= mutation.effect.amount <= 0xFFFF:
            raise _error(mutation.effect.location, "mutation cycle count must fit the 16-bit timer")
        result.append(
            {
                "name": mutation.name,
                "protocol": mutation.protocol,
                "condition": mutation.condition.to_dict(),
                "effect": {
                    "kind": mutation.effect.kind,
                    "amount": mutation.effect.amount,
                    "pin": mutation.effect.pin,
                    "variable": mutation.effect.variable,
                    "mask": mutation.effect.mask,
                    "pin_index": (
                        _physical_pin(bindings[f"{protocol.name}.{mutation.effect.pin}"], mutation.effect.location)[1]
                        if mutation.effect.pin is not None
                        else None
                    ),
                },
            }
        )
    return result


def _validate_contracts(
    program: Program,
    protocols: Mapping[str, Protocol],
    bindings: Mapping[str, str],
) -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = []
    for contract in program.contracts:
        if contract.protocol not in protocols:
            raise _error(contract.location, f"contract targets unknown protocol {contract.protocol!r}")
        protocol = protocols[contract.protocol]
        pins = {pin.name: pin for pin in protocol.pins}
        records: list[dict[str, Any]] = []
        for assertion in contract.assertions:
            normalized = " ".join(assertion.split())
            stable = re.fullmatch(
                r"stable \( (\w+) \) while (\w+) == ([01])(?: except \w+)*",
                normalized,
            )
            high_width = re.fullmatch(
                r"high_width \( (\w+) \) (>=|<=|<) (\d+) cycles",
                normalized,
            )
            event_within = re.fullmatch(
                r"(rise|fall) \( (\w+) \) within (\d+) cycles after (rise|fall) \( (\w+) \)",
                normalized,
            )
            negative = re.fullmatch(r"not \( (\w+) == ([01]) \)", normalized)
            if stable:
                if " except " in normalized:
                    raise _error(
                        contract.location,
                        "contract exceptions are not yet lowerable to the runtime monitor",
                    )
                pin_name, guard_name, guard_value = stable.groups()
                for pin_name_to_check in (pin_name, guard_name):
                    if pin_name_to_check not in pins:
                        raise _error(contract.location, f"unknown contract pin {pin_name_to_check!r}")
                records.append(
                    {
                        "kind": "stable",
                        "pin": int(bindings_for_protocol_pin(protocol, pin_name, bindings)),
                        "guard_pin": int(bindings_for_protocol_pin(protocol, guard_name, bindings)),
                        "guard_value": int(guard_value),
                    }
                )
            elif high_width:
                pin_name, operator, cycles_text = high_width.groups()
                if pin_name not in pins:
                    raise _error(contract.location, f"unknown contract pin {pin_name!r}")
                cycles = int(cycles_text)
                if not 1 <= cycles <= 0xFFFF:
                    raise _error(contract.location, "contract cycle bound must fit sixteen bits")
                records.append(
                    {
                        "kind": {">=": "high_width_min", "<": "high_width_strict",
                                 "<=": "high_width_max"}[operator],
                        "pin": int(bindings_for_protocol_pin(protocol, pin_name, bindings)),
                        "cycles": cycles,
                    }
                )
            elif event_within:
                target_edge, target_name, cycles_text, source_edge, source_name = event_within.groups()
                for pin_name_to_check in (target_name, source_name):
                    if pin_name_to_check not in pins:
                        raise _error(contract.location, f"unknown contract pin {pin_name_to_check!r}")
                cycles = int(cycles_text)
                if not 1 <= cycles <= 0xFFFF:
                    raise _error(contract.location, "contract cycle bound must fit sixteen bits")
                records.append(
                    {
                        "kind": "event_within",
                        "target_pin": int(bindings_for_protocol_pin(protocol, target_name, bindings)),
                        "source_pin": int(bindings_for_protocol_pin(protocol, source_name, bindings)),
                        "target_edge": target_edge,
                        "source_edge": source_edge,
                        "cycles": cycles,
                    }
                )
            elif negative:
                pin_name, value = negative.groups()
                if pin_name not in pins:
                    raise _error(contract.location, f"unknown contract pin {pin_name!r}")
                records.append(
                    {
                        "kind": "not",
                        "pin": int(bindings_for_protocol_pin(protocol, pin_name, bindings)),
                        "value": int(value),
                    }
                )
            else:
                raise _error(contract.location, f"unsupported contract assertion {assertion!r}")
        result.append(
            {
                "name": contract.name,
                "protocol": contract.protocol,
                "assertions": list(contract.assertions),
                "records": records,
            }
        )
    return result


def bindings_for_protocol_pin(
    protocol: Protocol, pin_name: str, bindings: Mapping[str, str]
) -> int:
    """Return the already-resolved physical index for a protocol role."""

    binding = bindings.get(f"{protocol.name}.{pin_name}")
    if binding is None:
        raise CompileError(f"no physical binding for contract pin {protocol.name}.{pin_name}")
    return _physical_pin(binding, protocol.location)[1]


def _diagram(ir: Mapping[str, Any]) -> str:
    lines = ["digraph chimaera {", "  rankdir=LR;"]
    for protocol in ir["protocols"]:
        name = protocol["name"]
        lines.append(f'  subgraph "cluster_{name}" {{')
        lines.append(f'    label="{name}";')
        for state in protocol["states"]:
            node = f"{name}_{state['id']}"
            lines.append(f'    {node} [label="{state["name"]}"];')
            for successor in state["successors"]:
                target = f"{name}_{successor['target']}"
                label = "event" if successor["condition"] is None else "when"
                lines.append(f'    {node} -> {target} [label="{label}"];')
            if state["timeout_target"] is not None:
                target = f"{name}_{state['timeout_target']}"
                lines.append(
                    f'    {node} -> {target} [label="timeout {state["timeout_cycles"]}cy"];'
                )
        lines.append("  }")
    lines.append("}")
    return "\n".join(lines) + "\n"


def _waveform(ir: Mapping[str, Any]) -> str:
    lines = [
        "Chimaera textual event/action expectation",
        f"clock_hz={ir['clock_hz']} +1cy counts the synchronized firing edge inclusively",
        "Armed source actions before mutations and monitor masking. See manifest for packed gaps.",
        "",
    ]
    for protocol in ir["protocols"]:
        lines.append(f"protocol {protocol['name']} entry={protocol['states'][0]['name']}")
        for state in protocol["states"]:
            event = state["event_kind_name"]
            action_parts: list[str] = []
            for action in state["actions"]:
                if action["kind"] in {"drive", "release"}:
                    action_parts.append(
                        f"{action['kind']} {action['pin']}"
                        + (f" {action.get('value')}" if action.get("value") else "")
                    )
                elif action["kind"] == "shift_out":
                    action_parts.append(f"shift_out {action['variable']} to {action['pin']}")
                elif action["kind"] == "sample":
                    action_parts.append(f"sample {action['pin']}->{action['variable']}")
                elif action["kind"] == "count":
                    action_parts.append(f"count {action['variable']}")
                else:
                    action_parts.append(f"reset {action['variable']}")
            actions = ", ".join(action_parts) if action_parts else "no pin/data action"
            lines.append(f"  {state['name']}: on {event} => +1cy {actions}")
            if state["timeout_target_name"] is not None:
                lines.append(
                    f"    timeout {state['timeout_cycles']}cy -> {state['timeout_target_name']}"
                )
        lines.append("")
    return "\n".join(lines)


def _randomized_test(object_bytes: bytes, program_crc: int, chip_loadable: bool) -> str:
    encoded = base64.b64encode(object_bytes).decode("ascii")
    seed = program_crc ^ 0xC41A_E2A5
    return f'''"""Generated deterministic randomized test for a Chimaera host object."""

import base64
import random
import sys
from pathlib import Path


if (Path.cwd() / "compiler").is_dir():
    sys.path.insert(0, str(Path.cwd()))

from compiler import ChipReferenceModel, load_host_object
from compiler.backend import pack_program
from compiler.rtl_replay import run_runtime_replay


OBJECT = base64.b64decode("{encoded}")
SEED = {seed}
STEPS = 256
CHIP_LOADABLE = {chip_loadable!r}


def replay():
    loaded = load_host_object(OBJECT)
    if loaded.ir["mutations"] and not CHIP_LOADABLE:
        raise RuntimeError("generated mutation replay awaits the hardware lowering for this effect")
    model = ChipReferenceModel(loaded, starting=True)
    random_source = random.Random(SEED)
    trace = []
    rtl_trace = []
    previous_inputs = 0
    for _ in range(STEPS):
        synchronized_inputs = random_source.randrange(256)
        rising_edges = (~previous_inputs & synchronized_inputs) & 0xff
        falling_edges = (previous_inputs & ~synchronized_inputs) & 0xff
        result = model.step(synchronized_inputs)
        assert not (
            result.drive_value & result.drive_enable & model.open_drain_mask
        ), "open-drain pin was actively driven high"
        contexts = list(result.contexts.values())
        context_0 = contexts[0]
        context_1 = contexts[1] if len(contexts) > 1 else None
        release_enable = 0 if result.contract_release_pulse else None
        rtl_trace.append((
            synchronized_inputs,
            rising_edges,
            falling_edges,
            context_0.drive_value,
            release_enable if release_enable is not None else context_0.drive_enable,
            context_1.drive_value if context_1 is not None else 0,
            (release_enable if release_enable is not None else context_1.drive_enable)
            if context_1 is not None else 0,
        ))
        trace.append((
            result.drive_value,
            result.drive_enable,
            tuple((name, step.state_after, step.fired) for name, step in result.contexts.items()),
        ))
        previous_inputs = synchronized_inputs
    if CHIP_LOADABLE:
        rtl_output = run_runtime_replay(pack_program(loaded.ir), rtl_trace)
        assert "PASS: generated runtime replay" in rtl_output, rtl_output
    return trace


first = replay()
second = replay()
assert first == second, "fixed-seed reference replay is not deterministic"
print(f"PASS: {{STEPS}} randomized cycles, seed={{SEED}}, final={{first[-1]}}")
'''


def _rearm_paths(protocols, image):
    """Bound the gap from a firing to the next source state, including helpers.

    A physical row gets service on its firing edge or, with a competitor,
    on the next edge. Every comparison helper matches unconditionally.
    A timeout takes the direct target and bypasses normal predicates.
    """
    if image is None:
        return {}
    names = [f"{p['name']}.{s['name']}" for p in protocols for s in p["states"]]
    paths = {}
    for pc, name in enumerate(names):
        paths[name] = []
        row = image.descriptors[pc]
        if row >> 35 & 65535:
            paths[name].append(dict(via="timeout", target=names[row >> 101 & 31],
                                    gap=len(protocols)))
        if not row & 7:
            continue
        depth = 1
        while True:
            gap = depth * len(protocols)
            yes, no = row >> 91 & 31, row >> 96 & 31
            paths[name].append(dict(via=f"match {depth}", target=names[yes], gap=gap))
            if no < len(names):
                if no != yes:
                    paths[name].append(dict(via="default", target=names[no], gap=gap))
                break
            row = image.descriptors[no]
            depth += 1
    return paths


def compile_source(
    source: str,
    *,
    clock_hz: int,
    bindings: Mapping[str, str],
    fault_seed: int = 1,
    fault_threshold: int = 255,
) -> Compilation:
    """Parse, statically check, and compile DSL source into a host object."""

    if clock_hz <= 0:
        raise CompileError("clock_hz must be greater than zero")
    if not 1 <= fault_seed <= 0xFFFF:
        raise CompileError("fault_seed must be a non-zero 16-bit value")
    if type(fault_threshold) is not int or not 0 <= fault_threshold <= 255:
        raise CompileError("fault threshold must be an integer in 0..255")
    program = parse(source)
    protocols_by_name: dict[str, Protocol] = {}
    for protocol in program.protocols:
        if protocol.name in protocols_by_name:
            raise _error(protocol.location, f"duplicate protocol {protocol.name!r}")
        protocols_by_name[protocol.name] = protocol
    if len(protocols_by_name) > 2:
        raise CompileError("v1 hardware supports at most two active protocol contexts")

    protocol_ir: list[dict[str, Any]] = []
    owner: dict[str, str] = {}
    open_drain: set[str] = set()
    for protocol in program.protocols:
        compiled, output_bindings, open_drain_bindings = _compile_protocol(
            protocol,
            clock_hz,
            bindings,
        )
        for physical in output_bindings:
            if physical in owner:
                raise CompileError(
                    f"output pin ownership conflict: {owner[physical]} and {protocol.name} both claim {physical}"
                )
            owner[physical] = protocol.name
        open_drain.update(open_drain_bindings)
        protocol_ir.append(compiled)

    unknown_bindings = sorted(set(bindings) - {
        f"{protocol.name}.{pin.name}"
        for protocol in program.protocols
        for pin in protocol.pins
    })
    if unknown_bindings:
        raise CompileError(f"binding(s) do not name declared roles: {', '.join(unknown_bindings)}")

    mutation_ir = _validate_mutations(program, protocols_by_name, bindings)
    contract_ir = _validate_contracts(program, protocols_by_name, bindings)
    state_count = sum(len(protocol["states"]) for protocol in protocol_ir)
    if state_count > 128:
        raise CompileError(f"program uses {state_count} states; descriptor memory limit is 128")

    ir: dict[str, Any] = {
        "format": "chimaera-host-ir-v1",
        "clock_hz": clock_hz,
        "fault_seed": fault_seed,
        # Retain the nominal v1 IR field and its CRC-derived replay seed.
        # Hardware timing qualifications belong in the deployment manifest.
        "fixed_event_to_output_latency_cycles": 1,
        "protocols": protocol_ir,
        "mutations": mutation_ir,
        "contracts": contract_ir,
    }
    # Omit the default to retain byte-for-byte compatibility with v1 objects.
    if fault_threshold != 255:
        if not any(m["effect"]["kind"] in {"flip_bits", "delay"} for m in mutation_ir):
            raise CompileError("a fault threshold requires a flip or delay mutation")
        ir["fault_threshold"] = fault_threshold
    timed_cycles = {}
    for protocol in protocol_ir:
        witness = _autonomous_cycle(protocol["states"], include_timeouts=True)
        if witness is not None:
            timed_cycles[protocol["name"]] = protocol["states"][witness]["name"]
    lowering_error = None
    try:
        packed_program = pack_program(ir)
    except PackingError as error:
        lowering_error = str(error)
        packed_program = None
    payload = json.dumps(ir, sort_keys=True, separators=(",", ":")).encode("utf-8")
    crc = binascii.crc32(payload) & 0xFFFFFFFF
    object_bytes = _OBJECT_MAGIC + struct.pack(">I", len(payload)) + payload + struct.pack(">I", crc)
    sha256 = hashlib.sha256(object_bytes).hexdigest()
    paths = _rearm_paths(protocol_ir, packed_program)
    spacing = max((path["gap"] for items in paths.values() for path in items), default=None)
    manifest: dict[str, Any] = {
        "object_format": "chimaera-host-ir-v1",
        "lowering_error": lowering_error,
        "possible_autonomous_cycles": timed_cycles,
        "chip_loadable": packed_program is not None,
        "loader_stream_available": packed_program is not None,
        "program_sha256": sha256,
        "program_crc32": f"{crc:08x}",
        "maximum_response_latency_cycles": 1 if packed_program and not mutation_ir else None,
        "armed_unmodified_action_inclusive_cycles": 1 if packed_program else None,
        "source_successor_paths": paths,
        "end_to_end_protocol_spacing_cycles": None,
        "maximum_rearm_latency_cycles": (
            len(protocol_ir) if packed_program is not None else None
        ),
        "minimum_safe_inter_event_spacing_cycles": spacing,
        "spacing_scope": "one source transition including helpers, conditional on active contexts",
        "configuration_sclk_max_hz": clock_hz // 4,  # legacy exclusive ceiling
        "configuration_timing": {
            "ceiling_is_exclusive": True,
            "recommended_half_period_clocks": 25,
            "minimum_supported_half_period_clocks": 4,
            "cs_setup_hold_idle_clocks": 6,
        },
        "maximum_active_contexts": len(protocol_ir),
        "state_descriptors": state_count,
        "packed_state_descriptors": (
            len(packed_program.descriptors) if packed_program is not None else None
        ),
        "loader_crc16": (
            f"{packed_program.crc16:04x}" if packed_program is not None else None
        ),
        "fault_seed": f"{fault_seed:04x}",
        **({"fault_threshold": fault_threshold} if fault_threshold != 255 else {}),
        "timing_contracts": sum(len(contract["records"]) for contract in contract_ir),
        "owned_pins": sorted(owner),
        "open_drain_pins": sorted(open_drain),
        "worst_case_mailbox_occupancy_bytes": 0,
        "proofs": {
            "bounded_control_flow": (
                "unknown (possible timer-driven cycle)" if timed_cycles
                else "pass (every cycle needs an external edge)"
            ),
            "fixed_reaction_latency": (
                "one inclusive edge for armed ordinary actions, before mutations and monitor masking"
                if packed_program else "unknown (host only)"
            ),
            "output_ownership": "pass",
            "open_drain_low_only": "pass",
            "valid_successors": "pass",
            "stackless_program_region": "pass",
            "bounded_mailbox": "pass (mailbox operations not yet exposed by DSL)",
            "configuration_interface_isolated": "pass (only uio bindings are accepted)",
            "clock_durations_resolved": "pass",
            "timing_contract_records": (
                "pass (hardware records and runtime monitor)"
                if contract_ir and packed_program is not None
                else "host only" if contract_ir else "pass (no contracts armed)"
            ),
            "shared_execution_schedulability": (
                f"conditional (pending-first reload, allow up to {spacing} clocks from a fire "
                "to the next source state, excluding protocol waits and subsequent deadlines)"
                if packed_program is not None
                else "deferred until all source features lower to the execution ABI"
            ),
        },
        "outstanding": [
            "Add DSL timing requirements and discharge the inter-event spacing assumption",
            "Lower pattern events, seeded random_bits conditions, and bidirectional direction changes",
        ],
    }
    return Compilation(
        ir,
        manifest,
        object_bytes,
        _diagram(ir),
        _waveform(ir),
        _randomized_test(object_bytes, crc, packed_program is not None),
        packed_program,
    )
