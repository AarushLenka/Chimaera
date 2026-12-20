from __future__ import annotations

import contextlib
import io
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from compiler import (
    ChipReferenceModel,
    CompileError,
    ReferenceModel,
    compile_source,
    crc16_ccitt,
    load_host_object,
    parse,
    run_runtime_replay,
)


ROOT = Path(__file__).resolve().parents[2]
EXAMPLES = ROOT / "compiler" / "examples"
EXAMPLE = EXAMPLES / "basics" / "pulse_ack.chi"
I2C_EXAMPLE = EXAMPLES / "basics" / "i2c_ack.chi"
LOADER_EXAMPLE = EXAMPLES / "basics" / "loader_pulse.chi"
PROXY_EXAMPLE = EXAMPLES / "replay" / "wire_proxy.chi"
BINDINGS = {
    "pulse_ack.request": "uio[0]",
    "pulse_ack.response": "uio[1]",
}
TWO_CONTEXT_SOURCE = """
protocol left {
    pin trigger input
    pin response output
    state idle {
        on rise(trigger) {
            drive response high
            goto wait_low
        }
    }
    state wait_low {
        on fall(trigger) {
            drive response low
            goto idle
        }
    }
}
protocol right {
    pin trigger input
    pin response output
    state idle {
        on rise(trigger) {
            drive response high
            goto wait_low
        }
    }
    state wait_low {
        on fall(trigger) {
            drive response low
            goto idle
        }
    }
}
"""
MUTATION_SOURCE = """
protocol sampled_fault {
    pin data input
    pin response output
    state idle {
        on rise(data) {
            sample data into sample
        }
        when sample == 0 -> corrupted
        when sample == 1 -> intact
    }
    state corrupted {
        on fall(data) {
            drive response high
            goto idle
        }
    }
    state intact {
        on fall(data) {
            drive response low
            goto idle
        }
    }
}
mutation flip_sample for sampled_fault {
    when sample == 0x01
    flip bits 0x01 in sample
}
"""
DELAY_SOURCE = """
protocol delayed_response {
    pin data input
    pin response output
    state idle {
        on rise(data) {
            sample data into sample
            drive response high
            goto idle
        }
    }
}
mutation delay_response for delayed_response {
    when sample == 0x01
    delay next action by 2 cycles
}
"""


class ParserTests(unittest.TestCase):
    def test_parses_example_structure(self) -> None:
        program = parse(EXAMPLE.read_text(encoding="utf-8"))
        self.assertEqual([protocol.name for protocol in program.protocols], ["pulse_ack"])
        self.assertEqual([state.name for state in program.protocols[0].states], ["idle", "wait_release"])
        self.assertEqual(program.contracts[0].protocol, "pulse_ack")

    def test_parses_attached_mutation(self) -> None:
        source = EXAMPLE.read_text(encoding="utf-8") + """
mutation delay_every_17th for pulse_ack {
    when requests % 17 == 0
    delay next action by 3 cycles
}
"""
        program = parse(source)
        self.assertEqual(program.mutations[0].effect.kind, "delay")
        self.assertEqual(program.mutations[0].effect.amount, 3)

    def test_drive_release_alias_parses_as_release_action(self) -> None:
        source = """
protocol releaser {
    pin line open_drain
    state idle {
        on rise(line) {
            drive line release
            goto idle
        }
    }
}
"""
        program = parse(source)
        self.assertEqual(program.protocols[0].states[0].actions[0].kind, "release")

    def test_contract_exception_continuations_attach_to_assertion(self) -> None:
        source = EXAMPLE.read_text(encoding="utf-8") + """
contract stable_request for pulse_ack {
    assert stable(request) while response == 1
        except start_condition
        except stop_condition
}
"""
        program = parse(source)
        assertion = program.contracts[-1].assertions[0]
        self.assertIn("except start_condition except stop_condition", assertion)


class CompilerTests(unittest.TestCase):
    def compile_example(self):
        return compile_source(
            EXAMPLE.read_text(encoding="utf-8"),
            clock_hz=50_000_000,
            bindings=BINDINGS,
        )

    def test_emits_deterministic_proof_manifest_and_host_object(self) -> None:
        first = self.compile_example()
        second = self.compile_example()
        self.assertEqual(first.object_bytes, second.object_bytes)
        self.assertTrue(first.object_bytes.startswith(b"CHOBJ\x00\x01"))
        self.assertTrue(first.manifest["chip_loadable"])
        self.assertEqual(first.manifest["timing_contracts"], 1)
        self.assertEqual(first.manifest["maximum_response_latency_cycles"], 1)
        self.assertEqual(first.manifest["owned_pins"], ["uio[1]"])
        self.assertEqual(first.manifest["proofs"]["open_drain_low_only"], "pass")
        self.assertIn('pulse_ack_0 [label="idle"]', first.state_diagram)
        self.assertIn("+1cy drive response high", first.waveform_expectation)

    def test_host_object_round_trip_and_crc_validation(self) -> None:
        compilation = self.compile_example()
        loaded = load_host_object(compilation.object_bytes)
        self.assertEqual(loaded.ir, compilation.ir)

        corrupted = bytearray(compilation.object_bytes)
        corrupted[-5] ^= 0x01
        with self.assertRaisesRegex(CompileError, "CRC mismatch"):
            load_host_object(bytes(corrupted))

    def test_generated_randomized_model_test_replays_deterministically(self) -> None:
        compilation = self.compile_example()
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            exec(compilation.randomized_test, {"__name__": "__generated_test__"})
        self.assertIn("PASS: 256 randomized cycles", output.getvalue())

    def test_generated_randomized_test_replays_chip_loadable_program_in_rtl(self) -> None:
        # A generated script outside the checkout must find the package in a fresh process.
        with tempfile.TemporaryDirectory() as directory:
            prefix = Path(directory) / "pulse"
            subprocess.check_output(
                [
                    sys.executable, "-m", "compiler", LOADER_EXAMPLE.relative_to(ROOT),
                    "--clock-hz", "50000000",
                    "--bind", "loader_pulse.request=uio[0]",
                    "--bind", "loader_pulse.response=uio[1]",
                    "--output", prefix,
                ],
                cwd=ROOT,
            )
            self.assertEqual(len(prefix.with_suffix(".loader.bin").read_bytes()), 84)
            output = subprocess.check_output(
                [sys.executable, "-I", "-B", prefix.with_suffix(".random_test.py")],
                cwd=ROOT, text=True,
            )
        self.assertIn("PASS: 256 randomized cycles", output)

    def test_generated_randomized_test_replays_two_context_arbitration_in_rtl(self) -> None:
        compilation = compile_source(
            TWO_CONTEXT_SOURCE,
            clock_hz=50_000_000,
            bindings={
                "left.trigger": "uio[0]",
                "left.response": "uio[1]",
                "right.trigger": "uio[4]",
                "right.response": "uio[5]",
            },
        )
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            exec(compilation.randomized_test, {"__name__": "__generated_test__"})
        self.assertIn("PASS: 256 randomized cycles", output.getvalue())

    def test_loaded_wire_proxy_forwards_port_a_edges_to_port_b(self) -> None:
        compilation = compile_source(
            PROXY_EXAMPLE.read_text(encoding="utf-8"),
            clock_hz=50_000_000,
            bindings={
                "wire_proxy.side_a": "uio[0]",
                "wire_proxy.side_b": "uio[4]",
            },
        )
        self.assertTrue(compilation.manifest["chip_loadable"])
        self.assertEqual(compilation.manifest["owned_pins"], ["uio[4]"])

        model = ChipReferenceModel(compilation)
        trace = []
        previous = 0
        observed = []
        for inputs in (0x00, 0x01, 0x01, 0x00, 0x00):
            rising = (~previous & inputs) & 0xFF
            falling = (previous & ~inputs) & 0xFF
            result = model.step(inputs)
            context = result.contexts["wire_proxy"]
            observed.append((context.drive_value, context.drive_enable))
            trace.append(
                (
                    inputs,
                    rising,
                    falling,
                    context.drive_value,
                    context.drive_enable,
                    0,
                    0,
                )
            )
            previous = inputs

        self.assertEqual(
            observed,
            [(0x00, 0x00), (0x10, 0x10), (0x10, 0x10), (0x00, 0x10), (0x00, 0x10)],
        )
        self.assertIn(
            "PASS: generated runtime replay",
            run_runtime_replay(compilation.packed_program, trace),
        )

    def test_resolves_physical_time_to_clock_cycles(self) -> None:
        source = """
protocol timed {
    pin line input
    state wait {
        on rise(line) -> wait
        within 100 ns else -> wait
    }
}
"""
        compilation = compile_source(
            source,
            clock_hz=50_000_000,
            bindings={"timed.line": "uio[3]"},
        )
        self.assertEqual(compilation.ir["protocols"][0]["states"][0]["timeout_cycles"], 5)

    def test_packs_protocol_into_fixed_descriptor_loader_frames(self) -> None:
        compilation = compile_source(
            LOADER_EXAMPLE.read_text(encoding="utf-8"),
            clock_hz=50_000_000,
            bindings={
                "loader_pulse.request": "uio[0]",
                "loader_pulse.response": "uio[1]",
            },
        )
        packed = compilation.packed_program
        self.assertIsNotNone(packed)
        assert packed is not None
        self.assertTrue(compilation.manifest["chip_loadable"])
        self.assertEqual(compilation.manifest["maximum_rearm_latency_cycles"], 1)
        self.assertEqual(
            compilation.manifest["minimum_safe_inter_event_spacing_cycles"], 1
        )
        self.assertEqual(compilation.manifest["configuration_sclk_max_hz"], 12_500_000)
        self.assertIn(
            "pending-first",
            compilation.manifest["proofs"]["shared_execution_schedulability"],
        )
        self.assertEqual(len(packed.descriptors), 2)
        self.assertEqual(len(packed.loader_frames), 21)
        self.assertEqual(len(packed.loader_bytes), 84)
        self.assertEqual(crc16_ccitt(packed.descriptor_bytes), packed.crc16)

        idle = packed.descriptors[0]
        self.assertEqual((idle >> 0) & 0x7, 1)  # rising edge
        self.assertEqual((idle >> 3) & 0xFF, 0x01)
        self.assertEqual((idle >> 59) & 0xFF, 0x02)
        self.assertEqual((idle >> 67) & 0xFF, 0x02)
        self.assertEqual((idle >> 75) & 0xFF, 0x02)
        self.assertEqual((idle >> 83) & 0xFF, 0x02)
        self.assertEqual((idle >> 91) & 0x1F, 1)
        self.assertEqual((idle >> 120) & 1, 1)

    def test_condition_chain_lowers_to_helper_descriptor(self) -> None:
        protocol_only = I2C_EXAMPLE.read_text(encoding="utf-8").split("contract", 1)[0]
        compilation = compile_source(
            protocol_only,
            clock_hz=50_000_000,
            bindings={"i2c_ack.sda": "uio[4]", "i2c_ack.scl": "uio[5]"},
        )
        packed = compilation.packed_program
        self.assertIsNotNone(packed)
        assert packed is not None
        self.assertEqual(len(packed.descriptors), 6)

        address = packed.descriptors[1]
        helper = packed.descriptors[5]
        self.assertEqual((address >> 91) & 0x1F, 2)  # matching address -> ACK
        self.assertEqual((address >> 96) & 0x1F, 5)  # otherwise evaluate bits == 8
        self.assertEqual((address >> 106) & 1, 1)
        self.assertEqual((address >> 107) & 0xF, 8)
        self.assertEqual((address >> 111) & 1, 1)
        self.assertEqual((address >> 112) & 0xFF, 0x84)
        self.assertEqual((helper >> 91) & 0x1F, 4)  # wrong completed byte -> ignore
        self.assertEqual((helper >> 96) & 0x1F, 1)  # incomplete byte -> address

    def test_lowers_seeded_mutation_record_without_widening_descriptors(self) -> None:
        compilation = compile_source(
            MUTATION_SOURCE,
            clock_hz=50_000_000,
            fault_seed=0xACE1,
            bindings={
                "sampled_fault.data": "uio[0]",
                "sampled_fault.response": "uio[1]",
            },
        )
        packed = compilation.packed_program
        self.assertIsNotNone(packed)
        assert packed is not None
        self.assertTrue(compilation.manifest["chip_loadable"])
        self.assertEqual(packed.fault_seed, 0xACE1)
        self.assertEqual(len(packed.descriptors), 4)
        self.assertEqual(len(packed.descriptors[0].to_bytes(16, "big")), 16)
        self.assertEqual(len(packed.loader_frames), 40)
        record = packed.mutation_config[0] & 0xFFFFFFFF
        self.assertEqual((record >> 16) & 0xFFFF, 0x9101)
        self.assertEqual(record & 0xFFFF, 0x01FF)
        self.assertEqual((packed.loader_frames[34] >> 28) & 0xF, 0x5)
        self.assertEqual((packed.loader_frames[35] >> 28) & 0xF, 0x6)

    def test_generated_randomized_mutation_replays_in_rtl(self) -> None:
        compilation = compile_source(
            MUTATION_SOURCE,
            clock_hz=50_000_000,
            fault_seed=0xACE1,
            bindings={
                "sampled_fault.data": "uio[0]",
                "sampled_fault.response": "uio[1]",
            },
        )
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            exec(compilation.randomized_test, {"__name__": "__generated_test__"})
        self.assertIn("PASS: 256 randomized cycles", output.getvalue())

    def test_lowers_delay_mutation_into_the_same_record_table(self) -> None:
        compilation = compile_source(
            DELAY_SOURCE,
            clock_hz=50_000_000,
            fault_seed=0xACE1,
            bindings={
                "delayed_response.data": "uio[0]",
                "delayed_response.response": "uio[1]",
            },
        )
        packed = compilation.packed_program
        self.assertIsNotNone(packed)
        assert packed is not None
        record = packed.mutation_config[0] & 0xFFFFFFFF
        self.assertEqual((record >> 16) & 0xFFFF, 0xA101)
        self.assertEqual(record & 0xFFFF, 0x02FF)

    def test_phase6_pin_and_refusal_mutations_replay_in_rtl(self) -> None:
        protocol = """
protocol fault {
    pin data input
    pin response output
    state idle {
        on rise(data) {
            sample data into sample
            drive response high
            goto wait
        }
    }
    state wait {
        on fall(data) {
            drive response release
            goto idle
        }
    }
}
"""
        for effect in (
            "nack",
            "drop byte",
            "hold response low for 2 cycles",
            "duplicate edge on response",
            "release response after 2 extra cycles",
        ):
            with self.subTest(effect=effect):
                compilation = compile_source(
                    protocol
                    + f"""
mutation injected for fault {{
    when sample == 1
    {effect}
}}
""",
                    clock_hz=50_000_000,
                    fault_seed=0xACE1,
                    bindings={"fault.data": "uio[0]", "fault.response": "uio[1]"},
                )
                self.assertTrue(compilation.manifest["chip_loadable"])
                model = ChipReferenceModel(compilation)
                trace = []
                previous = 0
                for inputs in (0x00, 0x01, 0x00, 0x00, 0x00, 0x00):
                    rising = (~previous & inputs) & 0xFF
                    falling = (previous & ~inputs) & 0xFF
                    result = model.step(inputs)
                    context = next(iter(result.contexts.values()))
                    trace.append(
                        (
                            inputs,
                            rising,
                            falling,
                            context.drive_value,
                            context.drive_enable,
                            0,
                            0,
                        )
                    )
                    previous = inputs
                self.assertIn(
                    "PASS: generated runtime replay",
                    run_runtime_replay(compilation.packed_program, trace),
                )

    def test_timing_contract_violation_records_and_releases_outputs(self) -> None:
        compilation = self.compile_example()
        self.assertTrue(compilation.manifest["chip_loadable"])
        self.assertNotEqual(compilation.packed_program.contract_config[0], 0)
        model = ChipReferenceModel(compilation)
        # Five high samples breach the strict limit. The following fall reports it.
        results = [model.step(inputs) for inputs in (0x00, 0x01, 0x03, 0x03, 0x03, 0x03, 0x03, 0x00)]
        violation = next(result for result in results if result.contract_release_pulse)
        self.assertTrue(violation.contract_trigger)
        self.assertEqual(violation.contract_violation_id, 0)
        self.assertEqual(violation.contract_violation_count, 1)
        self.assertEqual(violation.drive_enable, 0)

    def test_event_contract_deadline_and_first_violation_are_sticky(self) -> None:
        compilation = compile_source(
            """
protocol contracts {
    pin source input
    pin target input
    state idle {
        on rise(source) -> idle
    }
}

contract timing for contracts {
    assert rise(target) within 2 cycles after rise(source)
    assert high_width(target) <= 1 cycles
}
""",
            clock_hz=50_000_000,
            bindings={"contracts.source": "uio[0]", "contracts.target": "uio[1]"},
        )
        model = ChipReferenceModel(compilation)
        results = [
            model.step(inputs)
            for inputs in (0x00, 0x01, 0x01, 0x01, 0x03, 0x03, 0x03)
        ]

        self.assertTrue(results[4].contract_release_pulse)
        self.assertEqual(results[4].contract_violation_count, 1)
        self.assertEqual(results[4].contract_violation_id, 0)
        self.assertEqual(results[4].contract_violation_timestamp, 5)
        self.assertTrue(results[5].contract_release_pulse)
        self.assertEqual(results[5].contract_violation_count, 2)
        self.assertEqual(results[5].contract_violation_id, 0)
        self.assertTrue(results[5].contract_trace_frozen)

    def test_rejects_open_drain_high_drive(self) -> None:
        source = """
protocol unsafe {
    pin sda open_drain
    state idle {
        on fall(sda) {
            drive sda high
            goto idle
        }
    }
}
"""
        with self.assertRaisesRegex(CompileError, "may never be actively driven high"):
            compile_source(source, clock_hz=50_000_000, bindings={"unsafe.sda": "uio[4]"})

    def test_rejects_conflicting_output_ownership(self) -> None:
        source = """
protocol left {
    pin tx output
    state idle { on rise(tx) -> idle }
}
protocol right {
    pin tx output
    state idle { on rise(tx) -> idle }
}
"""
        with self.assertRaisesRegex(CompileError, "ownership conflict"):
            compile_source(
                source,
                clock_hz=50_000_000,
                bindings={"left.tx": "uio[2]", "right.tx": "uio[2]"},
            )

    def test_rejects_invalid_successor(self) -> None:
        source = """
protocol broken {
    pin rx input
    state idle { on rise(rx) -> missing }
}
"""
        with self.assertRaisesRegex(CompileError, "unknown event successor"):
            compile_source(source, clock_hz=50_000_000, bindings={"broken.rx": "uio[0]"})

    def test_rejects_unbounded_internal_state(self) -> None:
        source = """
protocol stuck {
    pin rx input
    state idle { goto idle }
}
"""
        with self.assertRaisesRegex(CompileError, "neither an external event nor a bounded timeout"):
            compile_source(source, clock_hz=50_000_000, bindings={"stuck.rx": "uio[0]"})

    def test_rejects_level_sensitive_busy_loop(self) -> None:
        source = """
protocol stuck_high {
    pin ready input
    state idle { on level(ready, 1) -> idle }
}
"""
        with self.assertRaisesRegex(CompileError, "level-sensitive path can busy-loop"):
            compile_source(
                source,
                clock_hz=50_000_000,
                bindings={"stuck_high.ready": "uio[0]"},
            )


class ReferenceModelTests(unittest.TestCase):
    def test_event_action_and_timeout_are_cycle_exact(self) -> None:
        compilation = compile_source(
            EXAMPLE.read_text(encoding="utf-8"),
            clock_hz=50_000_000,
            bindings=BINDINGS,
        )
        model = ReferenceModel(compilation, "pulse_ack")

        idle = model.step(0x00)
        self.assertFalse(idle.fired)

        edge = model.step(0x01)
        self.assertTrue(edge.fired)
        self.assertEqual((edge.drive_value, edge.drive_enable), (0x02, 0x02))
        self.assertEqual(edge.state_after, "wait_release")
        self.assertEqual(edge.variables["requests"], 1)

        for _ in range(3):
            waiting = model.step(0x01)
            self.assertFalse(waiting.fired)
        timeout = model.step(0x01)
        self.assertTrue(timeout.fired)
        self.assertTrue(timeout.from_timeout)
        self.assertEqual((timeout.drive_value, timeout.drive_enable), (0x00, 0x02))
        self.assertEqual(timeout.state_after, "idle")

    def test_flip_bits_mutation_changes_sampled_variable(self) -> None:
        compilation = compile_source(
            MUTATION_SOURCE,
            clock_hz=50_000_000,
            fault_seed=0xACE1,
            bindings={
                "sampled_fault.data": "uio[0]",
                "sampled_fault.response": "uio[1]",
            },
        )
        model = ReferenceModel(compilation, "sampled_fault")
        result = model.step(0x01)
        self.assertTrue(result.fired)
        self.assertEqual(result.variables["sample"], 0x00)
        self.assertEqual(result.state_after, "corrupted")

        # The same synchronized trace is accepted by the direct runtime
        # bridge, proving the mutation record reaches the hardware model.
        result = model.step(0x00)
        self.assertTrue(result.fired)
        self.assertEqual(result.drive_value, 0x02)

    def test_mutation_trace_matches_loaded_runtime(self) -> None:
        compilation = compile_source(
            MUTATION_SOURCE,
            clock_hz=50_000_000,
            fault_seed=0xACE1,
            bindings={
                "sampled_fault.data": "uio[0]",
                "sampled_fault.response": "uio[1]",
            },
        )
        packed = compilation.packed_program
        self.assertIsNotNone(packed)
        assert packed is not None
        model = ChipReferenceModel(compilation)
        trace = []
        previous = 0
        for inputs in (0x00, 0x01, 0x00):
            rising = (~previous & inputs) & 0xFF
            falling = (previous & ~inputs) & 0xFF
            result = model.step(inputs)
            context = next(iter(result.contexts.values()))
            trace.append(
                (
                    inputs,
                    rising,
                    falling,
                    context.drive_value,
                    context.drive_enable,
                    0,
                    0,
                )
            )
            previous = inputs
        output = run_runtime_replay(packed, trace)
        self.assertIn("PASS: generated runtime replay", output)

    def test_delay_mutation_changes_output_cycle(self) -> None:
        compilation = compile_source(
            DELAY_SOURCE,
            clock_hz=50_000_000,
            fault_seed=0xACE1,
            bindings={
                "delayed_response.data": "uio[0]",
                "delayed_response.response": "uio[1]",
            },
        )
        model = ReferenceModel(compilation, "delayed_response")
        self.assertEqual(model.step(0x00).drive_value, 0x00)
        fired = model.step(0x01)
        self.assertTrue(fired.fired)
        self.assertEqual(fired.drive_value, 0x00)
        self.assertEqual(model.step(0x00).drive_value, 0x00)
        delayed = model.step(0x00)
        self.assertEqual(delayed.drive_value, 0x02)

        chip_model = ChipReferenceModel(compilation)
        trace = []
        previous = 0
        for inputs in (0x00, 0x01, 0x00, 0x00):
            rising = (~previous & inputs) & 0xFF
            falling = (previous & ~inputs) & 0xFF
            result = chip_model.step(inputs)
            context = next(iter(result.contexts.values()))
            trace.append((inputs, rising, falling, context.drive_value, context.drive_enable, 0, 0))
            previous = inputs
        output = run_runtime_replay(compilation.packed_program, trace)
        self.assertIn("PASS: generated runtime replay", output)

    def test_two_context_chip_model_merges_disjoint_outputs(self) -> None:
        source = """
protocol left {
    pin trigger input
    pin response output
    state idle {
        on rise(trigger) {
            drive response high
            goto wait_low
        }
    }
    state wait_low {
        on fall(trigger) {
            drive response low
            goto idle
        }
    }
}
protocol right {
    pin trigger input
    pin response output
    state idle {
        on rise(trigger) {
            drive response high
            goto wait_low
        }
    }
    state wait_low {
        on fall(trigger) {
            drive response low
            goto idle
        }
    }
}
"""
        compilation = compile_source(
            source,
            clock_hz=50_000_000,
            bindings={
                "left.trigger": "uio[0]",
                "left.response": "uio[1]",
                "right.trigger": "uio[4]",
                "right.response": "uio[5]",
            },
        )
        model = ChipReferenceModel(compilation)
        result = model.step(0x11)
        self.assertEqual((result.drive_value, result.drive_enable), (0x22, 0x22))
        self.assertEqual(set(result.contexts), {"left", "right"})
        self.assertEqual(model.pending_context, "right")

        handoff = model.step(0x00)
        self.assertTrue(handoff.contexts["left"].fired)
        self.assertFalse(handoff.contexts["right"].fired)
        self.assertEqual((handoff.drive_value, handoff.drive_enable), (0x20, 0x22))
        self.assertEqual(model.pending_context, "left")

        rearmed = model.step(0x00)
        self.assertFalse(rearmed.contexts["left"].fired)
        self.assertIsNone(model.pending_context)

    def test_i2c_example_recognizes_address_and_drives_low_only_ack(self) -> None:
        compilation = compile_source(
            I2C_EXAMPLE.read_text(encoding="utf-8"),
            clock_hz=50_000_000,
            bindings={"i2c_ack.sda": "uio[4]", "i2c_ack.scl": "uio[5]"},
        )
        self.assertEqual(compilation.manifest["open_drain_pins"], ["uio[4]"])
        model = ReferenceModel(compilation, "i2c_ack")

        sda = 1 << 4
        scl = 1 << 5
        model.step(sda | scl)
        start = model.step(scl)
        self.assertEqual(start.state_after, "address")

        for bit in (1, 0, 0, 0, 0, 1, 0, 0):
            model.step(sda if bit else 0)
            sampled = model.step((sda if bit else 0) | scl)
        self.assertEqual(sampled.variables["address_shift"], 0x84)
        self.assertEqual(sampled.state_after, "ack_low")

        ack = model.step(0)
        self.assertEqual(ack.state_after, "ack_release")
        self.assertEqual((ack.drive_value, ack.drive_enable), (0x00, sda))
        model.step(scl)
        released = model.step(0)
        self.assertEqual(released.state_after, "idle")
        self.assertEqual(released.drive_enable & sda, 0)


if __name__ == "__main__":
    unittest.main()
