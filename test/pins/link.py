"""Serial configuration vectors and pin-only readback for both implementations."""
from binascii import crc_hqx
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
from typing import NamedTuple

from compiler import ChipReferenceModel, compile_source

ROOT = Path(__file__).resolve().parents[2]
IDLE = 4
RESUME = 0x30000001


class Sample(NamedTuple):
    ui: int
    bus: int
    uo: int
    value: int
    oe: int

    @property
    def driven(self):
        return self.value & self.oe


@dataclass
class Run:
    name: str
    start: int
    count: int
    program: object
    idle: int


class Link:
    def __init__(self, work):
        self.work = work
        self.vectors = []
        self.checks = []
        self.runs = []
        self.images = []
        self.silent = []
        self.reset()

    def drive(self, n, pins=0, ui=IDLE, rst=1, drain=0):
        self.vectors.extend([(rst, ui, pins, drain)] * n)

    def reset(self):
        self.drive(8, rst=0)
        self.drive(6)

    def frame(self, data, pins=0, bits=32, expected=None, mask=0xffffffff):
        # 50 MHz system clock, 10 MHz host SCLK. One CS interval per word.
        self.drive(4, pins, 0)
        first = len(self.vectors) + 1
        for bit in reversed(range(bits)):
            mosi = ((data >> bit) & 1) << 4
            self.drive(1, pins, mosi)
            self.drive(2, pins, mosi | 8)
            self.drive(2, pins, mosi)
        self.drive(5, pins)
        if expected is not None:
            assert bits == 32
            self.checks.append((first, expected, mask))

    def load(self, filename, bindings, idle=0, *, seed=1, corrupt=False, **options):
        source = (ROOT / "compiler" / "examples" / filename).read_text()
        program = compile_source(source, clock_hz=50_000_000, fault_seed=seed,
                                 bindings={k: f"uio[{v}]" for k, v in bindings.items()},
                                 **options)
        image = program.packed_program
        assert image and program.manifest["chip_loadable"], filename
        frames = image.loader_frames
        # Recompute CRC independently from the actual transmitted payload words.
        words = b"".join((f & 65535).to_bytes(2, "big") for f in frames if f >> 28 == 1)
        crc = crc_hqx(words, 0xffff)
        rows = len(words) // 16
        enabled = (1 << len(image.context_entries)) - 1
        assert len(words) == rows * 16 and 1 <= rows <= 32
        assert frames[0] == 0 and frames[-1] == RESUME
        assert frames[-2] == (0xe0000000 | ((rows - 1) << 22) | crc)
        self.frame(0, idle)
        start = len(self.vectors)
        for frame in frames[1:-2]:
            self.frame(frame, idle)
        status = (rows << 22) | (crc << 6) | (enabled << 4)
        self.frame(frames[-2] ^ int(corrupt), idle, expected=0x40000000 | status)
        self.silent.append((start, len(self.vectors)))
        self.frame(RESUME, idle, expected=(0x60000000 if corrupt else 0xc0000000) | status)
        if corrupt:
            self.frame(0x30000000, idle, expected=0x60000000 | status)
            self.silent.append((start, len(self.vectors)))
            return
        self.frame(RESUME, idle, expected=0x80000000 | status)
        self.images.append(dict(source=filename, seed=seed, descriptors=rows, frames=len(frames),
                                crc=f"{crc:04x}", loader_sha256=sha256(image.loader_bytes).hexdigest(),
                                bindings=bindings, options=options))
        self.program = program
        self.idle = idle

    def play(self, name, inputs):
        """Each independent replay begins with a just-loaded or restarted image."""
        start = len(self.vectors)
        drain = self.program.packed_program.open_drain_mask
        for pins in inputs:
            self.drive(1, pins, drain=drain)
        self.runs.append(Run(name, start, len(inputs), self.program, self.idle))

    def _batches(self, boundaries):
        """Run independent gate loads, retaining raw and aligned captures."""
        lines = (self.work / "pins.in").read_bytes().splitlines(keepends=True)
        prefix = lines[:boundaries[0]]
        assert boundaries[-1] == len(lines) and len(boundaries) == 5

        def batch(i):
            folder = self.work / f"batch{i}"
            folder.mkdir()
            payload = lines[boundaries[i]:boundaries[i+1]]
            (folder / "pins.in").write_bytes(b"".join(prefix + payload))
            subprocess.run(["vvp", os.environ["CHIMAERA_SIM"]], cwd=folder, check=True)
            result = (folder / "pins.out").read_bytes().splitlines(keepends=True)
            assert len(result) == len(prefix) + len(payload)
            return result[:len(prefix)], result[len(prefix):]

        with ThreadPoolExecutor(max_workers=4) as pool:
            batches = list(pool.map(batch, range(4)))
        with (self.work / "pins.out").open("wb") as out:
            out.writelines(batches[0][0])
            for head, body in batches:
                assert head == batches[0][0]
                out.writelines(body)

    def execute(self, boundaries=None):
        with (self.work / "pins.in").open("w") as stream:
            for rst, ui, pins, drain in self.vectors:
                stream.write(f"{rst:x} {ui:02x} {pins:02x} {drain:02x}\n")
        if boundaries and os.environ.get("CHIMAERA_GATES") == "1":
            self._batches(boundaries)
        else:
            subprocess.run(["vvp", os.environ["CHIMAERA_SIM"]], cwd=self.work, check=True)
        rows = (self.work / "pins.out").read_text().splitlines()
        assert len(rows) == len(self.vectors)
        for first, want, mask in self.checks:
            # Check both the external leading edge and the original observer
            # one system edge later. They differ for marginal duty cycles.
            for offset in (-1, 0):
                got = 0
                for i in range(first, first + 160, 5):
                    got = (got << 1) | (int(rows[i + offset].split()[2][-1], 16) & 1)
                assert got & mask == want, f"MISO at {first} offset {offset}: {got:08x} != {want:08x}"
        for start, end in self.silent:
            assert all(r.split()[-1] == '00' for r in rows[start:end]), start
        traces = {}
        for run in self.runs:
            raw = rows[run.start:run.start + run.count]
            traces[run.name] = samples = [Sample(*(int(v, 16) for v in r.split())) for r in raw]
            assert all(s.ui == IDLE for s in samples)
            mask = run.program.packed_program.open_drain_mask
            assert all(not (s.driven & mask) for s in samples)
            # Synchronizers delay changes two edges relative to the sampled
            # stimulus. Compare only observable outputs to the independent IR.
            model = ChipReferenceModel(run.program)
            for _ in range(5):
                model.step(run.idle)
            for i, s in enumerate(samples):
                m = model.step(samples[i-2].bus if i >= 2 else run.idle)
                expected = m.drive_enable, m.drive_value & m.drive_enable, int(m.contract_trigger)
                assert (s.oe, s.driven, s.uo >> 7) == expected, (run.name, i, s, expected)
        return traces

    def report(self, **result):
        data = dict(images=self.images, cycles=len(self.vectors), status_reads=len(self.checks),
                    result=result)
        print(json.dumps(result, sort_keys=True))
        (self.work / "report.json").write_text(json.dumps(data, indent=2) + "\n")
