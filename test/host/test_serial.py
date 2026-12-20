from hashlib import sha256
from pathlib import Path
import unittest

from compiler import CompileError, ReferenceModel, compile_source
from test_packed import replay

SOURCE = Path("compiler/examples/loaded/bridge.chi").read_text()
PINS = {"bridge.cs": "uio7", "bridge.sclk": "uio4", "bridge.mosi": "uio5", "bridge.tx": "uio1"}


class SerialTests(unittest.TestCase):
    def test_abi(self):
        program = compile_source(SOURCE, clock_hz=50_000_000, bindings=PINS)
        image = program.packed_program
        self.assertEqual((len(image.descriptors), len(image.loader_frames), image.crc16), (14, 117, 0x91fa))
        self.assertEqual(sha256(image.loader_bytes).hexdigest(),
                         "477da613f8ac74428a80a1c3fae9453367a2066586bf132fb4d4ad35affb8551")
        self.assertIn("shift_out payload to tx", program.waveform_expectation)

    def test_ambiguous_and_unsafe(self):
        out = "shift_out payload to tx"
        for replacement in ("shift_out missing to tx", "shift_out bits to tx", "shift_out payload to cs",
                            out + "\n        drive tx high", out + "\n        sample mosi into payload",
                            out + "\n        reset payload", out + "\n        " + out):
            with self.assertRaises(CompileError):
                compile_source(SOURCE.replace(out, replacement), clock_hz=50_000_000, bindings=PINS)
        for mode in ("open_drain", "bidirectional", "input"):
            with self.assertRaises(CompileError):
                compile_source(SOURCE.replace("tx output", "tx " + mode).replace("drive tx high", "release tx"),
                               clock_hz=50_000_000, bindings=PINS)
        other = SOURCE.replace("bridge", "other")
        pins = {**PINS, **{k.replace("bridge", "other"): v for k, v in PINS.items()}}
        with self.assertRaisesRegex(CompileError, "ownership"):
            compile_source(SOURCE + other, clock_hz=50_000_000, bindings=pins)

    def test_deferred_dynamic_bit_in_context_one(self):
        # Both fire on the same sample. Context 1 must retain its updated
        # low bit through the disarmed reload, then present it on the fall.
        source = """protocol serial {
    pin data input
    pin tx output
    state take {
        on rise(data) {
            sample data into byte
            goto send
        }
    }
    state send {
        on fall(data) {
            shift_out byte to tx
            goto take
        }
    }
}
"""
        image = compile_source(source + source.replace("serial", "other"), clock_hz=50_000_000,
                               bindings={"serial.data": "uio0", "serial.tx": "uio1",
                                         "other.data": "uio0", "other.tx": "uio2"})
        pins = [0, 0, 1, 1, 0, 0]
        semantic = ReferenceModel(image, "other")
        self.assertEqual([semantic.step(i).drive_enable for i in pins], [0, 0, 0, 0, 4, 4])
        result = replay(image, pins)[4]
        self.assertEqual((result.drive_enable, result.drive_value), (6, 6))
        self.assertEqual(result.contexts["other"].variables["byte"], 0)
