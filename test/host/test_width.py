from pathlib import Path
import unittest

from compiler import ChipReferenceModel, CompileError, compile_source


class WidthTests(unittest.TestCase):
    def image(self, op, n):
        source = Path("compiler/examples/basics/width.chi").read_text()
        return compile_source(source.replace("< 4", f"{op} {n}"), clock_hz=50_000_000,
                              bindings={"loader_pulse.request": "uio0", "loader_pulse.response": "uio1"})

    def test_strict_and_inclusive(self):
        for op in ("<", "<="):
            image = self.image(op, 4)
            self.assertEqual(image.manifest["chip_loadable"], op == "<")
            if op == "<=":
                self.assertIn("host only", image.manifest["lowering_error"])
            for width in (3, 4, 5):
                model = ChipReferenceModel(image)
                results = [model.step(v) for v in [0] + [1]*width + [0]*3]
                hits = [i for i, r in enumerate(results) if r.contract_release_pulse]
                self.assertEqual(hits, [5] if width >= 4 + (op == "<=") else [])

    def test_encodings(self):
        for n in (1, 65535):
            self.assertEqual(self.image("<", n).packed_program.contract_config[0], 0xb0000000 | n)
            self.assertFalse(self.image("<=", n).manifest["chip_loadable"])
        for n in (0, 65536):
            with self.assertRaises(CompileError):
                self.image("<", n)
