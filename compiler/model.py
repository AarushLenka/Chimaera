"""Cycle-step reference model for compiler-emitted reaction descriptors."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping, Protocol

from .backend import PackingError, _protocol_variables, pack_program
from .errors import CompileError


class _HasIR(Protocol):
    ir: Mapping[str, Any]


@dataclass(frozen=True)
class StepResult:
    fired: bool
    from_timeout: bool
    state_before: str
    state_after: str
    drive_value: int
    drive_enable: int
    variables: Mapping[str, int]


@dataclass(frozen=True)
class ChipStepResult:
    contexts: Mapping[str, StepResult]
    drive_value: int
    drive_enable: int
    contract_trigger: bool = False
    contract_violation_count: int = 0
    contract_violation_id: int = 0
    contract_release_pulse: bool = False
    contract_violation_timestamp: int = 0
    contract_trace_frozen: bool = False


def _eval_expr(expression: Mapping[str, Any], values: Mapping[str, int]) -> int:
    kind = expression["kind"]
    if kind == "number":
        return int(expression["value"])
    if kind == "name":
        name = str(expression["value"])
        if name not in values:
            raise CompileError(f"reference model has no value for {name!r}")
        return int(values[name])
    if kind == "unary":
        operand = _eval_expr(expression["left"], values)
        if expression["value"] == "!":
            return int(not operand)
        raise CompileError(f"unsupported unary operator {expression['value']!r}")
    if kind == "binary":
        left = _eval_expr(expression["left"], values)
        right = _eval_expr(expression["right"], values)
        operator = expression["value"]
        if operator == "||":
            return int(bool(left) or bool(right))
        if operator == "&&":
            return int(bool(left) and bool(right))
        if operator == "==":
            return int(left == right)
        if operator == "!=":
            return int(left != right)
        if operator == "<":
            return int(left < right)
        if operator == "<=":
            return int(left <= right)
        if operator == ">":
            return int(left > right)
        if operator == ">=":
            return int(left >= right)
        if operator == "%":
            if right == 0:
                raise CompileError("modulo-by-zero reached in reference model")
            return left % right
        raise CompileError(f"unsupported binary operator {operator!r}")
    raise CompileError(f"unsupported expression kind {kind!r}")


def _advance_lfsr(value: int) -> int:
    """Advance the shared 16-bit x^16+x^14+x^13+x^11+1 LFSR."""

    feedback = ((value >> 15) ^ (value >> 13) ^ (value >> 12) ^ (value >> 10)) & 1
    return ((value << 1) & 0xFFFF) | feedback


class ReferenceModel:
    """Interpret source states atomically without packing or contention."""

    def __init__(self, compilation: _HasIR, protocol: str):
        matches = [item for item in compilation.ir["protocols"] if item["name"] == protocol]
        if not matches:
            raise CompileError(f"compiled program has no protocol {protocol!r}")
        self.protocol = matches[0]
        self.states = {state["id"]: state for state in self.protocol["states"]}
        self.pin_indexes = {pin["name"]: pin["index"] for pin in self.protocol["pins"]}
        self.fault_threshold = compilation.ir.get("fault_threshold", 255)
        self.mutations = [
            mutation
            for mutation in compilation.ir.get("mutations", [])
            if mutation["protocol"] == protocol
        ]
        self.fault_lfsr = int(compilation.ir.get("fault_seed", 1))
        if self.fault_lfsr == 0:
            raise CompileError("fault seed must be non-zero")
        self.entry = self.state_id = int(self.protocol["entry_state"])
        self.timer = int(self.states[self.state_id]["timeout_cycles"])
        self.previous_inputs = 0
        self.drive_value = 0
        self.drive_enable = 0
        self.pending_action: tuple[int, int, int, int] | None = None
        self.pending_delay = 0
        self.pending_duplicate: tuple[int, int, int, int] | None = None
        self.pending_release_mask = 0
        self.pending_release_delay = 0
        self.hold_mask = 0
        self.hold_remaining = 0
        self.variables: dict[str, int] = {"transaction_count": 0}

    @property
    def state_name(self) -> str:
        return str(self.states[self.state_id]["name"])

    def _condition_values(self, inputs: int) -> dict[str, int]:
        values = dict(self.variables)
        for name, index in self.pin_indexes.items():
            values[name] = (inputs >> index) & 1
        return values

    def _event_matches(self, state: Mapping[str, Any], inputs: int) -> bool:
        kind = state["event_kind_name"]
        event_mask = int(state["event_mask"])
        rising = (~self.previous_inputs & inputs) & 0xFF
        falling = (self.previous_inputs & ~inputs) & 0xFF
        if kind == "none":
            return False
        if kind == "rise":
            matched = bool(rising & event_mask)
        elif kind == "fall":
            matched = bool(falling & event_mask)
        elif kind == "level":
            matched = (inputs & event_mask) == (int(state["event_value"]) & event_mask)
        elif kind == "rise_while_level":
            matched = bool(rising & event_mask)
        elif kind == "fall_while_level":
            matched = bool(falling & event_mask)
        else:
            raise CompileError(f"reference model cannot evaluate event kind {kind!r}")
        if matched and int(state["level_mask"]):
            level_mask = int(state["level_mask"])
            matched = (inputs & level_mask) == (int(state["level_value"]) & level_mask)
        return matched

    def _commit_action(self, action: tuple[int, int, int, int]) -> None:
        action_mask, action_value, oe_mask, oe_value = action
        self.drive_value = (self.drive_value & ~action_mask) | (action_value & action_mask)
        self.drive_enable = (self.drive_enable & ~oe_mask) | (oe_value & oe_mask)
        self.drive_value &= 0xFF
        self.drive_enable &= 0xFF

    def _tick_delayed_output(self) -> None:
        # Nonblocking whole-vector writes use the pre-edge registers. If
        # multiple writes mature, the last assignment to each vector wins.
        old = self.drive_value, self.drive_enable
        if self.pending_action is not None:
            if self.pending_delay <= 1:
                self._commit_action(self.pending_action)
                self.pending_action = None
                self.pending_delay = 0
            else:
                self.pending_delay -= 1

        if self.pending_duplicate is not None:
            self.drive_value, self.drive_enable = old
            self._commit_action(self.pending_duplicate)
            self.pending_duplicate = None

        if self.pending_release_mask:
            if self.pending_release_delay <= 1:
                self.drive_enable = old[1] & ~self.pending_release_mask
                self.pending_release_mask = 0
                self.pending_release_delay = 0
            else:
                self.pending_release_delay -= 1

        if self.hold_mask:
            self.drive_value, self.drive_enable = old
            self.drive_value &= ~self.hold_mask
            self.drive_enable |= self.hold_mask
            if self.hold_remaining <= 1:
                self.hold_mask = 0
                self.hold_remaining = 0
            else:
                self.hold_remaining -= 1

    def _execute(self, state, synchronized_inputs):
        value = state["action_value"]
        for state_action in state["actions"]:
            if state_action["kind"] == "shift_out":
                name = state_action["variable"]
                byte = self.variables.get(name, 0) & 255
                value = state["action_mask"] if byte & 1 else 0
                self.variables[name] = byte >> 1
            elif state_action["kind"] == "sample":
                bit = (synchronized_inputs >> self.pin_indexes[state_action["pin"]]) & 1
                old = self.variables.get(state_action["variable"], 0)
                self.variables[state_action["variable"]] = ((old << 1) | bit) & 0xFFFF
            elif state_action["kind"] == "count":
                name = state_action["variable"]
                self.variables[name] = (self.variables.get(name, 0) + 1) & 0xFFFF
            elif state_action["kind"] == "reset":
                self.variables[state_action["variable"]] = 0
        return value

    def _successor(self, state, inputs):
        values = self._condition_values(inputs)
        for successor in state["successors"]:
            condition = successor["condition"]
            if condition is None or _eval_expr(condition, values):
                return int(successor["target"])
        return self.state_id

    def step(self, synchronized_inputs: int, *, advance_fault: bool = True) -> StepResult:
        """Advance one clock using the already-synchronized 8-bit input sample."""

        if not 0 <= synchronized_inputs <= 0xFF:
            raise ValueError("synchronized_inputs must fit in 8 bits")
        old = self.drive_value, self.drive_enable
        self._tick_delayed_output()
        state = self.states[self.state_id]
        before = str(state["name"])
        event_match = self._event_matches(state, synchronized_inputs)
        from_timeout = (not event_match) and self.timer == 1
        fired = event_match or from_timeout

        if fired:
            action_mask = int(state["action_mask"])
            oe_mask = int(state["oe_mask"])
            output_action = (
                action_mask,
                self._execute(state, synchronized_inputs),
                oe_mask,
                int(state["oe_value"]),
            )
            # The first hardware fault slice mutates the sampled shift
            # register after the normal action update. This ordering makes a
            # captured byte reproducible while keeping output actions at the
            # original fixed one-cycle reaction point.
            mutation_values = self._condition_values(synchronized_inputs)
            delay_cycles = 0
            suppress_action = False
            hold_mask = 0
            hold_cycles = 0
            duplicate_mask = 0
            late_release_mask = 0
            late_release_cycles = 0
            for mutation in self.mutations:
                effect = mutation["effect"]
                if effect["kind"] not in {
                    "flip_bits",
                    "delay",
                    "nack",
                    "drop_byte",
                    "hold_low",
                    "duplicate_edge",
                    "late_release",
                }:
                    raise CompileError(
                        f"reference model cannot execute mutation effect {effect['kind']!r}"
                    )
                if effect["kind"] in {"flip_bits", "delay"}:
                    draw = (self.fault_lfsr >> 8) ^ (self.fault_lfsr & 0xff)
                    if draw > self.fault_threshold:
                        continue
                if _eval_expr(mutation["condition"], mutation_values):
                    if effect["kind"] == "flip_bits":
                        variable = effect["variable"]
                        if variable not in self.variables:
                            raise CompileError(
                                f"reference model has no mutation variable {variable!r}"
                            )
                        self.variables[variable] = (
                            self.variables[variable] ^ int(effect["mask"] or 0)
                        ) & 0xFFFF
                    elif effect["kind"] == "delay":
                        delay_cycles = int(effect["amount"] or 0)
                    elif effect["kind"] in {"nack", "drop_byte"}:
                        suppress_action = True
                    elif effect["kind"] == "hold_low":
                        pin_index = int(effect["pin_index"])
                        hold_mask |= 1 << pin_index
                        hold_cycles = max(hold_cycles, int(effect["amount"] or 0))
                    elif effect["kind"] == "duplicate_edge":
                        duplicate_mask |= 1 << int(effect["pin_index"])
                    elif effect["kind"] == "late_release":
                        late_release_mask |= 1 << int(effect["pin_index"])
                        late_release_cycles = max(
                            late_release_cycles, int(effect["amount"] or 0)
                        )

            effective_late_mask = late_release_mask & output_action[2] & ~output_action[3]
            effective_action = (
                output_action[0],
                output_action[1],
                output_action[2],
                (output_action[3] & ~effective_late_mask)
                | (old[1] & effective_late_mask),
            )
            if not suppress_action:
                if delay_cycles:
                    self.pending_action = effective_action
                    self.pending_delay = delay_cycles
                else:
                    self.drive_value, self.drive_enable = old
                    self._commit_action(effective_action)
                if duplicate_mask:
                    self.pending_duplicate = (
                        output_action[0] & duplicate_mask,
                        output_action[1],
                        output_action[2] & duplicate_mask,
                        effective_action[3],
                    )
                if effective_late_mask and late_release_cycles:
                    self.pending_release_mask = effective_late_mask
                    self.pending_release_delay = (delay_cycles + late_release_cycles) & 255
            if hold_mask and hold_cycles:
                self.drive_value, self.drive_enable = old
                self.hold_mask = hold_mask
                self.hold_remaining = hold_cycles
                self.drive_value &= ~hold_mask
                self.drive_enable |= hold_mask
            if advance_fault:
                self.fault_lfsr = _advance_lfsr(self.fault_lfsr)

            next_state = self.state_id
            if from_timeout:
                if state["timeout_target"] is not None:
                    next_state = int(state["timeout_target"])
            else:
                next_state = self._successor(state, synchronized_inputs)
            if next_state == self.entry and self.state_id != next_state:
                self.variables["transaction_count"] += 1
            self.state_id = next_state
            self.timer = int(self.states[self.state_id]["timeout_cycles"])
        elif self.timer > 0:
            self.timer -= 1

        self.previous_inputs = synchronized_inputs
        return StepResult(
            fired=fired,
            from_timeout=from_timeout,
            state_before=before,
            state_after=self.state_name,
            drive_value=self.drive_value,
            drive_enable=self.drive_enable,
            variables=dict(self.variables),
        )

    def rearm_step(self, synchronized_inputs: int) -> StepResult:
        """Consume a clock used only to reload this context's next descriptor."""

        if not 0 <= synchronized_inputs <= 0xFF:
            raise ValueError("synchronized_inputs must fit in 8 bits")
        self._tick_delayed_output()
        state_name = self.state_name
        self.previous_inputs = synchronized_inputs
        return StepResult(
            fired=False,
            from_timeout=False,
            state_before=state_name,
            state_after=state_name,
            drive_value=self.drive_value,
            drive_enable=self.drive_enable,
            variables=dict(self.variables),
        )


class PackedContext(ReferenceModel):
    """Execute physical rows, including zero-mask level tests inserted by lowering."""

    def __init__(self, compilation, protocol, image, context):
        super().__init__(compilation, protocol)
        self.shift_name, self.count_name = _protocol_variables(self.protocol)
        for variable in (self.shift_name, self.count_name):
            if variable:
                self.variables[variable] = 0
        names = [s["name"] for p in compilation.ir["protocols"] for s in p["states"]]
        self.states = {}
        for pc, word in enumerate(image.descriptors):
            kind = word & 7
            self.states[pc] = dict(
                name=names[pc] if pc < len(names) else f"compare@{pc}",
                event_kind_name=("none", "rise", "fall", "level", "rise_while_level",
                                 "fall_while_level")[kind],
                event_mask=word >> 3 & 255, event_value=word >> 11 & 255,
                level_mask=word >> 19 & 255, level_value=word >> 27 & 255,
                timeout_cycles=word >> 35 & 65535, sample_mask=word >> 51 & 255,
                action_mask=word >> 59 & 255, action_value=word >> 67 & 255,
                oe_mask=word >> 75 & 255, oe_value=word >> 83 & 255,
                timeout_target=word >> 101 & 31, word=word,
            )
        self.entry = self.state_id = image.context_entries[context]
        self.timer = self.states[self.state_id]["timeout_cycles"]

    def _execute(self, state, inputs):
        word = state["word"]
        value = state["action_value"]
        shift = self.variables.get(self.shift_name, 0)
        mode = word >> 124 & 3
        if mode == 2:
            # The predecoded value was captured at reload. The private
            # shifter cannot change again until this very firing.
            value = state["action_mask"] if shift & 1 else 0
        if word >> 122 & 1:
            shift = 0
        if word >> 123 & 1:
            shift = word >> 112 & 255
        if mode == 1:
            shift = (shift << 1 | bool(inputs & state["sample_mask"])) & 255
        elif mode == 2:
            shift >>= 1
        if self.shift_name:
            self.variables[self.shift_name] = shift
        if self.count_name:
            count = 0 if word >> 121 & 1 else self.variables[self.count_name]
            self.variables[self.count_name] = (count + (word >> 120 & 1)) & 15
        return value

    def _successor(self, state, inputs):
        word = state["word"]
        count_match = not (word >> 106 & 1) or self.variables[self.count_name] == word >> 107 & 15
        shift_match = not (word >> 111 & 1) or self.variables[self.shift_name] == word >> 112 & 255
        return word >> (91 if count_match and shift_match else 96) & 31


class ContractReferenceMonitor:
    """Cycle model for the compact hardware timing-contract records."""

    def __init__(self, compilation: _HasIR):
        self.records: list[dict[str, Any]] = []
        for context, protocol in enumerate(compilation.ir["protocols"]):
            slot = 0
            for contract in compilation.ir.get("contracts", []):
                if contract["protocol"] == protocol["name"]:
                    for record in contract["records"]:
                        self.records.append(dict(record, slot=context * 4 + slot))
                        slot += 1
        self.high_active = [False] * 8
        self.high_count = [0] * 8
        self.event_armed = [False] * len(self.records)
        self.event_timer = [0] * len(self.records)
        self.event_reported = [False] * len(self.records)
        self.reported = [False] * len(self.records)
        self.trigger = False
        self.trace_frozen = False
        self.violation_count = 0
        self.violation_id = 0
        self.timestamp = 0
        self.violation_timestamp = 0

    @staticmethod
    def _edge_seen(edge: str, pin: int, rising: int, falling: int) -> bool:
        if not 0 <= pin < 8:
            return False
        return bool((rising if edge == "rise" else falling) & (1 << pin))

    def step(self, inputs: int, rising: int, falling: int) -> bool:
        violation: tuple[int, int] | None = None
        for index, record in enumerate(self.records):
            kind = record["kind"]
            if kind == "stable":
                if (
                    ((inputs >> record["guard_pin"]) & 1) == record["guard_value"]
                    and ((rising | falling) & (1 << record["pin"]))
                ):
                    violation = (index, 1)
            elif kind == "high_width_min":
                if (
                    (falling & (1 << record["pin"]))
                    and self.high_active[record["pin"]]
                    and self.high_count[record["pin"]] < record["cycles"]
                ):
                    violation = (index, 2)
            elif kind in {"high_width_max", "high_width_strict"}:
                if (
                    (kind == "high_width_strict" or inputs & (1 << record["pin"]))
                    and self.high_active[record["pin"]]
                    and self.high_count[record["pin"]] >= record["cycles"]
                    and not self.reported[index]
                ):
                    violation = (index, 3)
            elif kind == "event_within":
                if self.event_armed[index] and self.event_timer[index] == 0 and not self.event_reported[index]:
                    violation = (index, 4)
            elif kind == "not":
                if (
                    ((inputs >> record["pin"]) & 1) == record["value"]
                    and not self.reported[index]
                ):
                    violation = (index, 5)

        # RTL clears using the prior active flag, even on the next rise.
        for index, record in enumerate(self.records):
            if record["kind"] in {"high_width_max", "high_width_strict"}:
                pin = record["pin"]
                if not self.high_active[pin] or falling & (1 << pin):
                    self.reported[index] = False

        for pin in range(8):
            if rising & (1 << pin):
                self.high_active[pin] = True
                self.high_count[pin] = 1
            elif falling & (1 << pin):
                self.high_active[pin] = False
                self.high_count[pin] = 0
            elif self.high_active[pin]:
                self.high_count[pin] = min(0xFFFF, self.high_count[pin] + 1)

        for index, record in enumerate(self.records):
            if record["kind"] == "event_within":
                if self._edge_seen(record["source_edge"], record["source_pin"], rising, falling):
                    self.event_armed[index] = True
                    self.event_timer[index] = record["cycles"]
                    self.event_reported[index] = False
                elif self.event_timer[index] and self._edge_seen(
                    record["target_edge"], record["target_pin"], rising, falling
                ):
                    self.event_armed[index] = False
                    self.event_timer[index] = 0
                elif self.event_armed[index] and self.event_timer[index]:
                    self.event_timer[index] -= 1
            if record["kind"] == "not" and ((inputs >> record["pin"]) & 1) != record["value"]:
                self.reported[index] = False

        self.timestamp += 1
        release = violation is not None
        if violation is not None:
            index, kind = violation
            first_violation = not self.trigger
            self.trigger = True
            self.trace_frozen = True
            self.violation_count = min(0xFF, self.violation_count + 1)
            if first_violation:
                self.violation_id = self.records[index]["slot"]
                self.violation_timestamp = self.timestamp
            if kind == 3 or kind == 5:
                self.reported[index] = True
            elif kind == 4:
                self.event_reported[index] = True
        return release

class ChipReferenceModel:
    """Run all compiled contexts against the same synchronized input sample."""

    def __init__(self, compilation: _HasIR, *, starting: bool = False):
        # Deserialized host objects carry IR only. Rebuild the physical image
        # deterministically. Host-only sources still have a semantic model.
        try:
            image = pack_program(compilation.ir)
        except PackingError:
            image = None
        self.contexts = {
            p["name"]: (PackedContext(compilation, p["name"], image, i)
                        if image else ReferenceModel(compilation, p["name"]))
            for i, p in enumerate(compilation.ir["protocols"])
        }
        self.open_drain_mask = 0
        for protocol in compilation.ir["protocols"]:
            for pin in protocol["pins"]:
                if pin["mode"] == "open_drain":
                    self.open_drain_mask |= 1 << int(pin["index"])
        # Runtime replay starts just after context 0 loads. Ordinary step
        # callers may start with both contexts already armed.
        self.pending_context = list(self.contexts)[1] if starting and len(self.contexts) == 2 else None
        self.fault_lfsr = int(compilation.ir.get("fault_seed", 1))
        self.contract_monitor = ContractReferenceMonitor(compilation)

    def step(self, synchronized_inputs: int) -> ChipStepResult:
        rearming = self.pending_context
        context_results = {
            name: (
                context.rearm_step(synchronized_inputs)
                if name == rearming
                else self._step_context(context, synchronized_inputs)
            )
            for name, context in self.contexts.items()
        }
        fired = [name for name, result in context_results.items() if result.fired]
        if fired:
            self.fault_lfsr = _advance_lfsr(self.fault_lfsr)
            for context in self.contexts.values():
                context.fault_lfsr = self.fault_lfsr
        if rearming is not None:
            # The pending reload owns this edge's single descriptor read. With
            # two contexts, at most the other context can generate new work.
            self.pending_context = fired[0] if fired else None
        else:
            # In declaration/context order, the first fire reloads immediately;
            # a simultaneous second fire is the bounded deferred request.
            self.pending_context = fired[1] if len(fired) > 1 else None
        drive_value = 0
        drive_enable = 0
        for result in context_results.values():
            overlap = drive_enable & result.drive_enable
            if overlap:
                raise CompileError(f"reference contexts drive overlapping mask 0x{overlap:02x}")
            drive_value |= result.drive_value & result.drive_enable
            drive_enable |= result.drive_enable
        if drive_value & drive_enable & self.open_drain_mask:
            raise CompileError("reference model attempted an active-high open-drain drive")
        rising_edges = (~getattr(self, "previous_inputs", 0) & synchronized_inputs) & 0xFF
        falling_edges = (getattr(self, "previous_inputs", 0) & ~synchronized_inputs) & 0xFF
        contract_release = self.contract_monitor.step(
            synchronized_inputs, rising_edges, falling_edges
        )
        self.previous_inputs = synchronized_inputs
        if contract_release:
            drive_enable = 0
        return ChipStepResult(
            context_results,
            drive_value & 0xFF,
            drive_enable & 0xFF,
            self.contract_monitor.trigger,
            self.contract_monitor.violation_count,
            self.contract_monitor.violation_id,
            contract_release,
            self.contract_monitor.violation_timestamp,
            self.contract_monitor.trace_frozen,
        )

    def _step_context(self, context: ReferenceModel, synchronized_inputs: int) -> StepResult:
        context.fault_lfsr = self.fault_lfsr
        return context.step(synchronized_inputs, advance_fault=False)
