"""Check only external pins. All indices count 20 ns samples within the application."""
from collections import Counter
from random import Random

import pytest


def edge(bits, level):
    return [i for i in range(1, len(bits)) if bits[i] == level and bits[i-1] != level]


def decode_key(clock, data):
    fall = edge(clock, 0)
    rise = edge(clock, 1)
    assert len(fall) == len(rise) == 11 and rise[-1] < len(clock) - 1, "clock count"
    lows = [b - a for a, b in zip(fall, rise)]
    highs = [b - a for a, b in zip(rise, fall[1:])]
    assert all(1500 <= w <= 2500 for w in lows + highs), "clock width"
    assert clock[0] == clock[-1] == data[0] == data[-1] == 1
    changes = sorted(edge(data, 0) + edge(data, 1))
    for i in changes:
        assert clock[i] == 1 and i < fall[-1], "data phase"
        j = next(j for j, t in enumerate(fall) if t > i)
        assert 250 <= fall[j] - i <= 1250, "setup"
        if j:
            assert 250 <= i - rise[j-1] <= 1250, "hold"
    assert len({sum(t < i for t in fall) for i in changes}) == len(changes), "glitch"
    bits = [data[i] for i in fall]
    assert bits[0] == 0 and bits[-1] == 1, "framing"
    assert sum(bits[1:10]) % 2 == 1, "parity"
    return sum(v << n for n, v in enumerate(bits[1:9])), bits, fall, rise, changes


def test_keyboard(chip):
    chip.load("loaded/keyboard.chi",
              {"keyboard.request": 0, "keyboard.clk": 1, "keyboard.data": 2}, idle=6)
    # Before granting the bus, test host inhibit separately on both wires.
    busy = [6]*15 + [4]*10 + [5]*12 + [4]*10 + [6]*10 + [2]*10 + [3]*12 + [2]*10
    # 100 us quiet with pull-ups, then a new request. Repeat without reloading.
    frame = [6]*5000 + [7]*16 + [6]*39984
    chip.play("keyboard", busy + frame*2)
    trace = chip.execute()["keyboard"]
    assert all(s.oe == 0 for s in trace[:len(busy)])
    assert all(not (s.oe & ~6) and not s.driven for s in trace)
    words = []
    for j in range(2):
        start_at = len(busy) + j * len(frame)
        t = trace[start_at:start_at + len(frame)]
        # The harness samples the resolved bus just before each rising edge.
        assert all(s.bus & 6 == (6 & ~last.oe) for last, s in zip(t, t[1:]))
        clock = [(s.bus >> 1) & 1 for s in t]
        data = [(s.bus >> 2) & 1 for s in t]
        word, bits, fall, rise, changes = decode_key(clock, data)
        assert word == 0x1c and fall == [5878 + i*3500 for i in range(11)]
        assert rise == [i+1750 for i in fall] and changes[0] == 5003
        assert not any(s.oe for s in t[rise[-1]:])
        words.append(f"{word:02x}")
        # Change parity midway through the high phase. The timing remains legal.
        bad = data.copy()
        bad[fall[9]-875:fall[10]-875] = [1]*3500
        with pytest.raises(AssertionError, match="parity"):
            decode_key(clock, bad)
        short = clock.copy()
        short[fall[0]+1499:rise[0]] = [1]*(rise[0]-fall[0]-1499)
        with pytest.raises(AssertionError, match="clock width"):
            decode_key(short, data)
    chip.report(words=words, bits=bits, fall=fall, rise=rise, changes=changes,
                frame_clocks=len(frame), busy_clocks=len(busy), inhibited_requests=2,
                rejected=["inverted parity", "1499-clock low"])


def random_batch(seed, count=128):
    """Mix guaranteed accepted, denied and partial frames in one continuous stream."""
    rng = Random(seed)
    packets = []
    for n in range(count):
        opcode = rng.randrange(256)
        length = 8
        if n % 4 == 0:
            opcode = 3
        elif n % 4 == 1:
            length = (n // 4) % 7 + 1
        elif n % 4 == 2:
            opcode = 3 ^ (1 << ((n // 4) % 8))
        packets.append((opcode, length))
    rng.shuffle(packets)
    for opcode, length in packets:
        times = [(rng.randint(4, 10), rng.randint(4, 10)) for _ in range(length)]
        yield opcode, length, rng.randint(4, 10), times, rng.randint(4, 10), (
            rng.randint(112, 148) if length == 8 else rng.randint(32, 100))


def check_packet(here, after, length, opcode):
    assert all(s.oe == 7 and s.driven == 4 for s in here[2:]), "premature output"
    assert all(not s.bus & 128 for s in here)
    assert all(s.bus & 128 for s in after)
    # Independent SPI receiver samples MOSI at external rising edges.
    sampled = edge([(s.bus >> 4) & 1 for s in here], 1)
    got = sum(((here[i].bus >> 5) & 1) << n for n, i in enumerate(reversed(sampled)))
    assert len(sampled) == length and got == opcode >> (8 - length)
    assert all(s.oe in (7, 15) for s in after)
    mark = [i for i, s in enumerate(after) if s.oe & 8]
    assert mark == ([2, 3, 4] if length == 8 else [2, 3]), "marker width"
    assert all(after[i].driven & 8 for i in mark)
    if length < 8 or got != 3:
        assert all(s.driven & 7 == 4 for s in after), "denied traffic"
        return "abort" if length < 8 else "deny"
    clock = [s.driven & 1 for s in after]
    rises = edge(clock, 1)
    assert rises == list(range(8, 104, 12))
    assert edge(clock, 0) == [i + 6 for i in rises]
    assert [i for i, s in enumerate(after) if not s.driven & 4] == list(range(2, 104))
    byte = 0
    for i in rises:
        assert len({s.driven & 2 for s in after[i-6:i+6]}) == 1, "data stability"
        byte = byte * 2 + ((after[i].driven >> 1) & 1)
    assert byte == 3, "downstream byte"
    assert all(s.driven & 7 == 4 for s in after[104:])
    return "allow"


def test_jitter(chip):
    chip.load("loaded/guard.chi", {"guard.cs": 7, "guard.sclk": 4, "guard.mosi": 5,
              "guard.clock": 0, "guard.data": 1, "guard.select": 2,
              "observer.cs": 7, "observer.mark": 3}, idle=128)
    seeds = [0x1C, 0x1BA0, 0x26A1, 0xC0DE]
    requests = [128]*16
    intervals = []
    widths, opcodes = set(), set()
    for seed in seeds:
        for code, length, setup, times, hold, gap in random_batch(seed):
            begin = len(requests)
            requests.extend([0]*setup)
            for n, (low, high) in enumerate(times):
                widths.add((low, high))
                value = (code >> (7-n) & 1) << 5
                requests.extend([value]*low + [value | 16]*high)
            requests.extend([value]*hold)
            stop = len(requests)
            requests.extend([128]*gap)
            intervals.append((begin, stop, len(requests), length, code, seed))
            if length == 8:
                opcodes.add(code)
    chip.play("stream", requests)
    trace = chip.execute()["stream"]
    counts, transitions, lengths = Counter(), Counter(), Counter()
    prev = None
    rejection_checked = False
    for begin, stop, end, length, code, seed in intervals:
        here, after = trace[begin:stop], trace[stop:end]
        try:
            if prev is not None:
                assert all(s.driven & 7 == 4 and s.oe == 7 for s in here[:2])
            kind = check_packet(here, after, length, code)
        except AssertionError as e:
            raise AssertionError(f"seed {seed}, input {code:02x}/{length}, sample {begin}") from e
        if kind == "allow" and not rejection_checked:
            # Invert a complete data cell. Clock count and data stability still pass.
            broken = after.copy()
            for i in range(2, 14):
                broken[i] = broken[i]._replace(value=broken[i].value ^ 2)
            with pytest.raises(AssertionError, match="downstream byte"):
                check_packet(here, broken, length, code)
            rejection_checked = True
        counts[kind] += 1
        lengths[str(length)] += 1
        if prev is not None:
            transitions[prev + "-" + kind] += 1
        prev = kind
    assert rejection_checked and len(lengths) == 8
    assert len(widths) == 49 and len(transitions) == 9
    assert len(opcodes) == 106 and len(intervals) == 512
    assert counts == {"allow": 128, "deny": 256, "abort": 128}
    chip.report(seeds=seeds, trials=len(intervals), counts=dict(counts),
                lengths=dict(lengths), width_pairs=len(widths), distinct_bytes=len(opcodes),
                transitions=dict(transitions), rejected="one wrong data cell")
