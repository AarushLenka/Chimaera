"""Implementation parity includes arbitrary traffic outside protocol contracts."""
import json
from pathlib import Path
import random
import unittest

from compiler import ChipReferenceModel, ReferenceModel, compile_source
from compiler.rtl_replay import run_runtime_replay

EXAMPLES = Path("compiler/examples")
CHAIN = (EXAMPLES / "basics/chain.chi").read_text()
BIND = {"chain.req": "uio0", "chain.response": "uio1"}


def replay(program, pins):
    model = ChipReferenceModel(program, starting=True)
    last = 0
    results, trace = [], []
    for value in pins:
        result = model.step(value)
        results.append(result)
        drives = [field for c in result.contexts.values()
                  for field in (c.drive_value, c.drive_enable)]
        trace.append((value, value & ~last, last & ~value, *(drives + [0, 0])[:4]))
        last = value
    run_runtime_replay(program.packed_program, trace)
    return results


class PackedTests(unittest.TestCase):
    def test_pinned_guard(self):
        spec = json.loads(Path("docs/pin-results.json").read_text())["guard"]["images"][0]
        image = compile_source((EXAMPLES / spec["source"]).read_text(), clock_hz=50_000_000,
                               bindings={k: f"uio{i}" for k, i in spec["bindings"].items()})
        rng = random.Random(3171346073)
        pins = bytes(rng.randrange(256) for _ in range(256))
        self.assertEqual(pins[:11].hex(), "7e50d4659edbc53cc3f3be")
        results = replay(image, pins)
        self.assertTrue(results[8].contexts["guard"].state_before.startswith("compare@"))
        self.assertTrue(results[8].contexts["observer"].fired)
        marker = results[10].contexts["observer"]
        self.assertEqual((marker.drive_value, marker.drive_enable), (8, 8))
        self.assertEqual(results[11].contexts["observer"].drive_enable, 0)

    def test_gaps(self):
        one = compile_source(CHAIN, clock_hz=50_000_000, bindings=BIND)
        self.assertEqual(one.manifest["minimum_safe_inter_event_spacing_cycles"], 2)
        source = ReferenceModel(one, "chain")
        source.step(1)
        self.assertEqual(source.step(0).drive_enable, 2)  # abstract atomic branch
        for gap in (1, 2, 3):
            result = replay(one, [0, 0] + [1]*gap + [0]*4)
            self.assertEqual(result[-1].drive_enable, 2 if gap >= 2 else 0)

        two = compile_source(CHAIN + """
protocol marker {
    pin req input
    state see {
        on rise(req) -> see
    }
}
""", clock_hz=50_000_000, bindings=dict(BIND, **{"marker.req": "uio0"}))
        self.assertEqual(two.manifest["minimum_safe_inter_event_spacing_cycles"], 4)
        for gap in range(1, 6):
            result = replay(two, [0, 0] + [1]*gap + [0]*4)
            # Context 0 wins first, then loses the helper reload to pending 1.
            self.assertEqual(result[-1].drive_enable, 2 if gap >= 3 else 0)

    def test_widths_and_priority(self):
        image = compile_source("""protocol narrow {
    pin data input
    state sample_bit {
        on rise(data) {
            count n
            sample data into byte
            goto sample_bit
        }
        within 2 cycles else -> clear
    }
    state clear {
        reset n
        count n
        reset byte
        sample data into byte
        within 1 cycle else -> sample_bit
    }
}""", clock_hz=50_000_000, bindings={"narrow.data": "uio0"})
        results = replay(image, [0, 1]*16 + [0, 0, 1])
        edge = results[31].contexts["narrow"]
        self.assertFalse(edge.from_timeout)
        self.assertEqual((edge.variables["n"], edge.variables["byte"]), (0, 255))
        self.assertTrue(results[33].contexts["narrow"].from_timeout)
        last = results[-1].contexts["narrow"].variables
        self.assertEqual((last["n"], last["byte"]), (1, 1))
