"""Mode-0 to 8N1. The oracle reads the input and output wires separately."""
from random import Random

import pytest

from loaded import roles, uart_word

CS, CLK, MOSI, TX, MARK = 128, 16, 32, 2, 8
PINS = roles("bridge", cs=7, sclk=4, mosi=5, tx=1)


def packet(bus, byte, half=6, gap=550, length=8):
    bus.extend([0]*half)
    for i in reversed(range(length)):
        d = MOSI if byte >> i & 1 else 0
        bus.extend([d]*half + [d | CLK]*half)
    bus.extend([0]*half)
    rise = len(bus)
    bus.extend([CS]*gap)
    return rise


def receive(trace):
    selected, clock, bits = False, False, []
    transfers = []
    for i, t in enumerate(trace):
        low, high = not t.bus & CS, bool(t.bus & CLK)
        if low and high and not clock:
            bits.append(int(bool(t.bus & MOSI)))
        if not low:
            assert not high
            if selected:
                assert len(bits) == 8, "SPI length"
                transfers.append((i, sum(v << (7-j) for j, v in enumerate(bits))))
                bits = []
        selected, clock = low, high
    assert not selected and not bits
    return transfers


def decode(trace, transfers, outputs, witness=False):
    assert len(transfers) == len(outputs)
    tx = [int(bool(t.driven & TX)) for t in trace]
    expected = [1]*len(trace)
    enables = [TX]*len(trace)
    last = 0
    for (rise, before), byte in zip(transfers, outputs):
        start = rise + 2
        assert last <= start and start + 500 <= len(tx), "UART overlap"
        centers = tx[start+25:start+500:50]
        assert centers[0] == 0 and centers[-1] == 1
        assert sum(b << j for j, b in enumerate(centers[1:9])) == byte, "UART data"
        expected[start:start+500] = uart_word(byte)
        last = start + 500
        if witness and before == 0xa5:
            # Concurrent start and marker, one deferred reload, two-clock timer.
            enables[start:start+3] = [TX | MARK]*3
    assert tx == expected, "UART width or idle"
    assert [t.oe for t in trace] == enables
    assert all((t.driven & MARK) == (t.oe & MARK) and t.ui == 4 and not t.uo & 128
               for t in trace)


def test_bridge(chip):
    chip.load("loaded/bridge.chi", PINS, idle=CS)
    rng = Random(777)
    inputs = list(range(256))
    rng.shuffle(inputs)
    bus = [CS]*12
    bounds = []
    for i, byte in enumerate(inputs):
        if not i % 64:
            bounds.append(len(chip.vectors) + len(bus))
        packet(bus, byte, rng.randint(5, 12), 525 + rng.randrange(60))
    chip.play("convert", bus)
    bounds.append(len(chip.vectors))
    trace = chip.execute(bounds)["convert"]
    assert bounds[0] == 14 + 118*169 + 12 and bounds[-1] == 201267
    transfers = receive(trace)
    observed = [b for _, b in transfers]
    assert observed == inputs
    decode(trace, transfers, observed)
    damaged = trace.copy()
    center = transfers[0][0] + 2 + 75
    damaged[center] = damaged[center]._replace(value=damaged[center].value ^ TX)
    with pytest.raises(AssertionError, match="UART data"):
        decode(damaged, transfers, observed)
    chip.report(distinct=len(set(observed)), stream_seed=777, uart_baud=1_000_000,
                first_bytes=bytes(observed[:8]).hex(), rejected="inverted data center",
                half_clocks=[5, 12], gaps=[525, 584], start_offset=2, symbol=50)


def predictions(inputs):
    """Count firing clocks from the wire protocol, independent of compiler states."""
    stages = [(0x1234 >> i) & 1 for i in range(16)]

    def advance(n):
        for _ in range(n):
            stages[:] = [stages[15] ^ stages[13] ^ stages[12] ^ stages[10]] + stages[:-1]

    advance(1)  # idle drive
    outputs = []
    for value in inputs:
        advance(1 + 2*7)  # select, then seven shared samples and seven witness comparisons
        if value == 0xa5:
            admitted = stages[7] == stages[15]  # inclusive threshold 127
            advance(1)  # eighth sample
            # If the first draw missed, A5 persists into the start firing.
            if admitted or stages[7] == stages[15]:
                value ^= 0x80
        else:
            advance(2)  # final sample and witness default comparison
        advance(1 + 1 + 10)  # simultaneous CS, witness release, data/stop/idle
        outputs.append(value)
    return outputs


def test_intervene(chip):
    pins = dict(PINS, **roles("witness", cs=7, sclk=4, mosi=5, mark=3))
    chip.load("loaded/intervene.chi", pins, idle=CS, seed=0x1234, fault_threshold=127)
    inputs = [0x42, 0xa5, 0x5a, 0xa5, 0x25, 0xa5, 0xa5, 0xa5, 0xff, 0xa5, 0x42]
    # Retain the entire first burst. Continue through several missed draws.
    inputs.extend([0xa5]*10 + [0x42])
    bus = [CS]*12
    for b in inputs:
        packet(bus, b)
    chip.play("inject", bus)
    trace = chip.execute()["inject"]
    transfers = receive(trace)
    assert [b for _, b in transfers] == inputs
    outputs = predictions(inputs)
    decode(trace, transfers, outputs, witness=True)
    selected = {b for a, b in zip(inputs, outputs) if a == 0xa5}
    assert selected == {0x25, 0xa5}
    assert all(a == b for a, b in zip(inputs, outputs) if a != 0xa5)
    chip.report(spi=bytes(inputs).hex(), uart=bytes(outputs).hex(),
                marked="a5", marker_clocks=3, changed=sum(a != b for a, b in zip(inputs, outputs)))


def test_overlap(chip):
    chip.load("loaded/bridge.chi", PINS, idle=CS)
    bus = [CS]*12
    packet(bus, 1, length=7)
    split = packet(bus, 0x80)
    first = packet(bus, 0x53, gap=60)
    packet(bus, 0xa6)
    last = packet(bus, 0x42)
    chip.play("invalid", bus)
    trace = chip.execute()["invalid"]
    with pytest.raises(AssertionError, match="SPI length"):
        receive(trace)
    # No reset on a short selection. Eighth bit comes from the next selection.
    # A complete byte during TX is lost. No spurious or queued reply follows.
    decode(trace, [(split, 3), (first, 0x53), (last, 0x42)], [3, 0x53, 0x42])
    chip.report(split="03", lost="a6", recovery="42")
