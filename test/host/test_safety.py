"""Compiler failure modes and conservative progress checks."""
import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from compiler import CompileError, compile_source
from compiler.cli import main

PULSE = Path("compiler/examples/basics/loader_pulse.chi").read_text()
UNPACKABLE = PULSE.replace("            goto wait_release\n        }", """        }
        when requests == 16 -> wait_release
        goto idle""")
SPIN = """protocol spin {
    pin req input
    pin response output
    state forever {
        on level(req, 1) {
            reset num
            drive response high
        }
        when num == 0 -> forever
        goto stop
    }
    state stop {
        on fall(req) {
            count num
            goto forever
        }
    }
}"""


class SafetyTests(unittest.TestCase):
    def test_progress(self):
        def build(source):
            return compile_source(source, clock_hz=50_000_000,
                                  bindings={"spin.req": "uio0", "spin.response": "uio1"})

        for source in (SPIN, SPIN.replace("        goto stop", "")):
            with self.assertRaisesRegex(CompileError, "busy-loop"):
                build(source)
        edge = SPIN.replace("level(req, 1)", "rise(req)")
        self.assertIn("counts the synchronized firing edge inclusively", build(edge).waveform_expectation)
        self.assertTrue(build(edge).manifest["proofs"]["bounded_control_flow"].startswith("pass"))
        timed = edge.replace("        goto stop", "        goto stop\n        within 1 cycle else -> forever")
        self.assertEqual(build(timed).manifest["possible_autonomous_cycles"], {"spin": "forever"})
        self.assertIn("unknown", build(timed).manifest["proofs"]["bounded_control_flow"])

    def test_reused_output(self):
        with tempfile.TemporaryDirectory() as d:
            source = Path(d) / "source.chi"
            prefix = Path(d) / "image"
            args = [str(source), "--output", str(prefix), "--clock-hz", "50000000",
                    "--bind", "loader_pulse.request=uio0", "--bind", "loader_pulse.response=uio1"]
            loader = prefix.with_suffix(".loader.bin")

            def compile_file(code, hardware=True, success=True):
                source.write_text(code)
                log = io.StringIO()
                with contextlib.redirect_stdout(log), contextlib.redirect_stderr(log):
                    try:
                        status = main(args + (["--hardware"] if hardware else []))
                    except SystemExit as e:
                        status = e.code
                self.assertEqual(status == 0, success, log.getvalue())
                return log.getvalue()

            for flag in ("--bind", "--clock-hz", "--fault-seed", "--fault-threshold"):
                compile_file(PULSE)
                args.extend([flag, "bad"])
                compile_file(PULSE, success=False)
                self.assertFalse(list(Path(d).glob("image.*")))
                del args[-2:]
            for bad in (UNPACKABLE, "protocol {"):
                compile_file(PULSE)
                self.assertEqual(len(loader.read_bytes()), 84)
                compile_file(bad, success=False)
                self.assertFalse(list(Path(d).glob("image.*")))
            compile_file(PULSE)
            self.assertIn("four ABI bits", compile_file(UNPACKABLE, hardware=False))
            self.assertFalse(loader.exists())
            self.assertIn("four ABI bits", prefix.with_suffix(".manifest.json").read_text())
            with patch.object(Path, "replace", side_effect=OSError("disk full")):
                self.assertIn("disk full", compile_file(PULSE, success=False))
            self.assertFalse(list(Path(d).glob("image.*")))
            compile_file(PULSE)
            self.assertEqual(len(loader.read_bytes()), 84)
