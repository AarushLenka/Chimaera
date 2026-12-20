"""The host threshold uses existing ABI bits and leaves all defaults intact."""
from pathlib import Path
import unittest

from compiler import ChipReferenceModel, CompileError, compile_source, load_host_object


class ThresholdTests(unittest.TestCase):
    source = (Path(__file__).resolve().parents[2] / "compiler/examples/loaded/fault.chi").read_text()

    def image(self, text=None, **kwargs):
        return compile_source(text or self.source, clock_hz=50_000_000,
                              bindings={"fault.probe": "uio[0]", "fault.flag": "uio[1]"},
                              **kwargs)

    def test_default_and_boundary(self):
        app = self.image()
        default = self.image(fault_threshold=255)
        self.assertEqual(app.object_bytes, default.object_bytes)
        self.assertEqual(app.packed_program, default.packed_program)
        self.assertNotIn("fault_threshold", app.ir)
        for threshold in (0, 1, 255):
            image = self.image(fault_threshold=threshold)
            record = image.packed_program.mutation_config[0]
            self.assertEqual(record & 255, threshold)
            self.assertEqual(image.packed_program.descriptors, app.packed_program.descriptors)
            model = ChipReferenceModel(load_host_object(image.object_bytes))
            model.step(1)
            for _ in range(3):
                model.step(1)
            self.assertEqual(model.step(0).drive_value, 2 if threshold >= 1 else 0)

    def test_refusals(self):
        for invalid in (-1, 256, True, 1.5):
            with self.assertRaisesRegex(CompileError, "threshold"):
                self.image(fault_threshold=invalid)
        with self.assertRaisesRegex(CompileError, "flip or delay"):
            self.image(self.source.split("mutation")[0], fault_threshold=0)

    def test_delay_record(self):
        text = self.source.replace("flip bits 1 in bit", "delay next action by 3 cycles")
        self.assertEqual(self.image(text, fault_threshold=17).packed_program.mutation_config[0]
                         & 65535, 0x0311)
