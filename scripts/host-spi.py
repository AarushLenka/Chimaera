"""Install a pulse image through external pins, then exercise timing and recovery."""
import argparse
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from compiler import compile_source
from compiler.loader import HALT, LoadError, install


class Master:
    def __init__(self, sim):
        self.sim = sim
        self.isolated = True
        self.period = 500, 500
        self.phase = 0
        self.fault = None

    def isolate(self, enabled):
        self.isolated = enabled

    def transfer(self, word, bits=32):
        assert self.isolated
        if word >> 28 == 14 and self.fault:
            word ^= self.fault
            self.fault = None
        high, low = self.period
        print(f"{word:08x} {high} {low} {self.phase} {bits}", file=self.sim.stdin, flush=True)
        reply = self.sim.stdout.readline().split()
        assert reply and reply[0] == "STATUS", reply
        status, self.oe, self.driven = [int(field, 16) for field in reply[1:]]
        return status


def exercise(port, image):
    assert install(port, image) == 0x80b28210 and not port.isolated
    print("Installed at 1 MHz, verified running status 80b28210")
    port.isolate(True)
    assert port.transfer(HALT) == 0x80b28210
    for high, low, correct in [(40, 60, 20), (50, 50, 10), (60, 40, 0),
                               (60, 60, 20), (80, 80, 20), (500, 500, 20)]:
        port.period = high, low
        reads = []
        for phase in range(20):
            port.phase = phase
            status = port.transfer(HALT)
            assert port.oe == 0
            reads.append(status)
            print("READ", high, low, phase, f"{status:08x}")
        assert set(reads) <= {0xc0b28210, 0xe0594108}
        assert reads.count(0xc0b28210) == correct
        print(f"{high}/{low} ns: {correct}/20 correct")
    port.period = 80, 80
    assert install(port, image) == 0x80b28210
    port.isolate(True)
    # Malformed inputs below intentionally bypass the trusted driver.
    port.transfer(0xdead, 16)
    assert port.transfer(0) & (1 << 28)
    port.transfer(0x10080001)
    assert port.transfer(0) & (1 << 29)
    port.fault = 1
    try:
        install(port, image)
    except LoadError as error:
        assert "60b28210" in str(error) and port.isolated and not port.oe
    else:
        raise AssertionError("bad CRC admitted")
    for frame in image.loader_frames[:-1]:
        port.transfer(frame)
    observed = [(port.oe, port.driven)]
    for word in [image.loader_frames[-2], HALT, 0]:
        port.transfer(word)
        observed.append((port.oe, port.driven))
    assert observed == [(0, 0), (2, 2), (2, 2), (0, 0)]
    print("Duplicate COMMIT test (OE, driven)", observed)
    assert install(port, image) == 0x80b28210 and not port.isolated
    print("PASS: isolated recovery from BEGIN")


def main():
    if not __debug__:
        raise SystemExit("assertions required")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gates", action="store_true")
    args = parser.parse_args()
    program = compile_source((ROOT / "compiler/examples/basics/loader_pulse.chi").read_text(),
                             clock_hz=50_000_000, bindings={"loader_pulse.request": "uio[0]",
                                                          "loader_pulse.response": "uio[1]"})
    sources = runpy.run_path(str(ROOT / "scripts/pin-tests.py"))["sources"]
    with tempfile.TemporaryDirectory() as directory:
        work = Path(directory)
        exe = work / "host.vvp"
        subprocess.run(["iverilog", "-g2012", "-s", "external_host", "-o", exe,
                        *sources(args.gates, work, False), ROOT / "test/pins/external_host.v"], check=True)
        with subprocess.Popen(["vvp", "-n", exe], text=True, stdin=subprocess.PIPE,
                              stdout=subprocess.PIPE) as sim:
            exercise(Master(sim), program.packed_program)
            sim.stdin.close()
            if sim.wait(timeout=10):
                raise RuntimeError("external host bench failed")


if __name__ == "__main__":
    main()
