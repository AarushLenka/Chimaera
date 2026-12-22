"""Decode the published pin files independently of the compiler and reference model."""
from collections import Counter
from dataclasses import dataclass
from hashlib import sha256
from itertools import groupby
import json
import os
from pathlib import Path

from timeline import ROOT, WORK

LAB = Path(os.environ["LAB"])
GDS = ROOT / "submission/gds/tt_um_chimaera.gds"
GDS_SHA = "3d62948f0333127f6fd4181c2861421ef62a48ae3f3c03d089a4b8815d2266d0"
HASHES = json.loads((ROOT / "docs/pin-hashes.json").read_text())
RESULTS = json.loads((ROOT / "docs/pin-results.json").read_text())


def stream(name, file):
    def read(level):
        return (LAB / "captures" / level / ("test_" + name) / file).read_bytes()
    raw = read("rtl")
    assert raw == read("gl") and sha256(raw).hexdigest() == HASHES[name][file]
    if name == "bridge":
        batches = [(LAB / "captures/gl/test_bridge" / f"batch{i}" / file)
                   .read_bytes().splitlines(True) for i in range(4)]
        assert all(b[:19968] == batches[0][:19968] for b in batches)
        assert b"".join(batches[0][:19968] + [v for b in batches for v in b[19968:]]) == raw
    return [tuple(int(x, 16) for x in line.split()) for line in raw.splitlines()]


def selected(values):
    for low, indices in groupby(range(len(values)), lambda j: values[j] == 0):
        if low:
            run = list(indices)
            yield run[0], run[-1] + 1


def rises(line, a, b):
    return [i for i in range(a, b) if line[i] and not line[i - 1]]


def msb(bits):
    return int("".join(map(str, bits)), 2)


def uart(samples):
    centers = samples[25::50]
    assert len(centers) == 10 and centers[0] == 0 and centers[9] == 1
    return msb(centers[8:0:-1])


@dataclass
class Packet:
    start: int
    cs: int
    edges: list
    rx: int
    tx: int | None
    ticks: int


class Trace:
    def __init__(self, name):
        self.name = name
        rows = stream(name, "pins.out")
        inputs = stream(name, "pins.in")
        assert len(inputs) == len(rows) == RESULTS[name]["cycles"]
        assert all(ui == u and peer == bus and od == 0
                   for (_, ui, peer, od), (u, bus, *_rest) in zip(inputs, rows))

        def bit(index, shift):
            return bytes(row[index] >> shift & 1 for row in rows)

        self.cs, self.clock, self.mosi = (bit(1, n) for n in (7, 4, 5))
        self.tx, self.mark = bit(3, 1), bit(4, 3)
        host, sclk, data = (bit(0, n) for n in (2, 3, 4))
        frames = []
        commands = list(selected(host))
        for a, b in commands:
            edges = rises(sclk, a, b)
            assert len(edges) == 32
            frames.append(msb(data[i] for i in edges))
        blob = b"".join(w.to_bytes(4, "big") for w in frames[:-1])
        spec = RESULTS[name]["images"][0]
        assert frames.count(0) == 1 and frames[-2:] == [0x30000001] * 2
        assert sha256(blob).hexdigest() == spec["loader_sha256"]
        self.descriptors = []
        for n in range(spec["descriptors"]):
            words = frames[1 + 8*n:9 + 8*n]
            self.descriptors.append(sum((w & 65535) << (16*i) for i, w in enumerate(words)))
        assert self.descriptors[4] == 0x200000a0001010001000019000000000
        # Offset zero in the figures is raw CS rise. All file indices start at zero.
        base = commands[-1][1]
        assert all(ui == 4 and not (uo & 128) and e in (2, 10) and (v & e & 8) == (e & 8)
                   for ui, _, uo, v, e in rows[base:])
        packets = []
        for left, right in selected(self.cs[base:]):
            start, cs = base + left, base + right
            edges = rises(self.clock, start, cs)
            rx = msb(self.mosi[j] for j in edges)
            packets.append(Packet(start, cs, edges, rx, None, 0))
        self.packets = packets
        accepted = packets if name != "overlap" else [packets[j] for j in (1, 2, 4)]
        cursor = base
        for item in accepted:
            start = item.cs + 2
            assert self.tx[cursor:start].count(0) == 0 and self.tx.index(0, cursor) == start
            frame = self.tx[start:start + 500]
            item.tx = uart(frame)
            assert frame == bytes(b for b in frame[25::50] for _ in range(50))
            cursor = start + 500
        assert self.tx[cursor:].count(0) == 0
        for t in packets:
            t.ticks = sum(self.mark[t.cs:t.cs + 8])
            should_mark = name == "intervene" and t.rx == 0xA5
            assert t.ticks == 3 * should_mark
            if should_mark:
                assert self.mark[t.cs + 2:t.cs + 5] == bytes([1] * 3)
        assert sum(self.mark[base:]) == sum(t.ticks for t in packets)
        print(name, len(packets), "selections,", len(frames), "host frames", flush=True)

    def record(self):
        return [vars(t) for t in self.packets]


def read():
    if not __debug__:
        raise RuntimeError("Keep assertions enabled")
    assert sha256(GDS.read_bytes()).hexdigest() == GDS_SHA
    bridge, fault, lost = (Trace(name) for name in ("bridge", "intervene", "overlap"))
    plain = bridge.packets
    assert sorted(t.rx for t in plain) == list(range(256))
    assert all(len(t.edges) == 8 and t.rx == t.tx for t in plain)
    assert [t.rx for t in plain[:2]] == [0xc7, 4]
    assert plain[0].start == 19968
    assert all(5 <= (t.cs - t.start) / 18 <= 12 for t in plain)
    assert all(525 <= u.start - t.cs <= 584 for t, u in zip(plain, plain[1:]))
    assert 525 <= len(bridge.cs) - plain[-1].cs <= 584
    fault_pairs = Counter((t.rx, t.tx) for t in fault.packets)
    assert all(len(t.edges) == 8 for t in fault.packets)
    assert fault_pairs == {(165, 37): 13, (165, 165): 3, (37, 37): 1,
                           (66, 66): 3, (90, 90): 1, (255, 255): 1}
    examples = [fault.packets[i] for i in (1, 4, 14)]
    assert [(t.rx, t.tx, t.ticks) for t in examples] == [(165, 37, 3), (37, 37, 0), (165, 165, 3)]
    assert [(len(t.edges), t.rx, t.tx) for t in lost.packets] == [
        (7, 1, None), (8, 128, 3), (8, 83, 83), (8, 166, None), (8, 66, 66)]
    cs = plain[1].cs
    damaged = bytearray(bridge.tx[cs+2:cs+502])
    damaged[75] ^= 1
    assert uart(damaged) == 5 != plain[1].rx
    (WORK / "samples.json").write_text(json.dumps(
        {x.name: x.record() for x in (bridge, fault, lost)}, indent=2) + "\n")
    return bridge, fault, lost


if __name__ == "__main__":
    read()
