"""Protocol checks deliberately use raw pin observations, never DUT state."""
import os
from pathlib import Path

import pytest

from link import Link, RESUME


@pytest.fixture
def chip(request):
    work = Path(os.environ["CHIMAERA_WORK"]) / request.node.name
    work.mkdir()
    return Link(work)


def roles(name, **pins):
    return {f"{name}.{key}": value for key, value in pins.items()}


def test_reconfigure(chip):
    # A truncated host frame is flagged on the next transaction.
    chip.frame(0xdead, bits=16)
    chip.frame(0, expected=0x10000000, mask=0x10000000)
    chip.frame(0x10080001)  # word one before word zero
    chip.frame(0, expected=0x20000000, mask=0x20000000)
    pulse = "basics/loader_pulse.chi"
    pins = roles("loader_pulse", request=0, response=1)
    chip.load(pulse, pins, corrupt=True)
    chip.load(pulse, pins)
    chip.play("pulse", [0]*6 + [1]*12 + [0]*8)
    chip.frame(0x30000000)
    chip.frame(0, expected=0xc0000000, mask=0xf0000000)
    chip.load("basics/i2c_ack.chi", roles("i2c_ack", sda=4, scl=5), idle=48)
    # Open-drain I²C master. A released SDA reads high unless the device sinks it.
    bus = [48]*250
    windows = []
    for low, high in [(250, 250), (65, 60)]:  # 100 and 400 kHz at 50 MHz
        for address in (0x43, 0x42):
            bus.extend([32]*high)  # START
            for n in reversed(range(8)):
                sda = ((address * 2 >> n) & 1) << 4
                bus.extend([sda]*low + [sda | 32]*high)
            bus.extend([16]*low)  # master releases SDA for the ninth clock
            windows.append((len(bus), high, address != 0x42))
            bus.extend([48]*high + [0]*low + [32]*high + [48]*250)  # STOP
    chip.play("ack", bus)
    traces = chip.execute()
    pulse_trace = traces["pulse"]
    assert [i for i,s in enumerate(pulse_trace) if s.driven] == [8, 9, 10, 11]
    assert all(s.oe == 2 for s in pulse_trace[8:])
    ack = traces["ack"]
    assert all(s.oe in (0,16) and not s.driven for s in ack)
    for start, high, nack in windows:
        assert all(bool(s.bus & 16) == nack and s.oe == (0 if nack else 16)
                   for s in ack[start:start+high])
        assert all(not s.oe for s in ack[start+high+2:start+high+60])
    assert not ack[-1].oe
    chip.report(rejections=["short frame", "word order", "bad CRC"], pulse_cycles=4,
                first_active_sample=8, i2c={"0x43":"NACK","0x42":"ACK"}, i2c_khz=[100, 400], reset_between=False)


def rising(trace, mask):
    return [i for i in range(1, len(trace))
            if trace[i].driven & mask and not trace[i-1].driven & mask]


def decode_pixel(trace):
    # V5/W timing windows in integer 20 ns clocks. The last low is the latch.
    starts = rising(trace, 2)
    assert len(starts) == 24
    first = next(i for i, s in enumerate(trace) if s.oe)
    assert starts[0] - first > 14_000
    assert all(s.oe == 2 for s in trace[first:])
    bits, widths = [], []
    for k, start in enumerate(starts):
        end = starts[k+1] if k < 23 else len(trace)
        high = next(i-start for i in range(start, end) if not trace[i].driven)
        low = end - start - high
        assert 11 <= high <= 19 or 29 <= high <= 50, f"illegal high {high}"
        assert (29 <= low <= 50 if k < 23 else low > 14_000)
        widths.append(high)
        bits.append(int(high >= 29))
    return int(''.join(map(str, bits)), 2), widths, starts


def test_pixel(chip):
    chip.load('loaded/pixel.chi', roles('pixel', start=0, data=1))
    chip.play('pixel', [0]*8 + [1]*32_000 + [0]*8)
    trace = chip.execute()['pixel']
    grb, widths, starts = decode_pixel(trace)
    assert grb == 0xff00ff
    assert widths == [32]*8 + [16]*8 + [32]*8
    assert all(b-a == 62 for a,b in zip(starts, starts[1:]))
    damaged = trace.copy()
    i = starts[0]
    damaged[i+23:i+32] = [trace[i+32]]*9
    with pytest.raises(AssertionError, match="illegal high 23"):
        decode_pixel(damaged)
    chip.report(grb=f"{grb:06x}", high_cycles=widths, period=62, rejected_high=23,
                first_rise=i, latch_low=len(trace)-starts[-1]-widths[-1])


def scan_peer(word):
    # A chain with a single IDCODE-selected device. Present a new TDO bit on
    # each falling clock after entry to Shift-DR, then let the TAP checker
    # verify that the actual TCK/TMS sequence visited exactly those states.
    inputs = [1]*720
    for i in range(32):
        start = 2 + 9*16 + i*16
        inputs[start:start+16] = [1 | (((word >> i) & 1) << 1)]*16
    return inputs + [0]*24


def decode_scan(trace):
    # State transitions from the TAP diagram, indexed by the sampled TMS.
    transitions = {
        'reset': ('idle', 'reset'), 'idle': ('idle', 'select'),
        'select': ('capture', 'select_ir'), 'capture': ('shift', 'exit'),
        'shift': ('shift', 'exit'), 'exit': ('pause', 'update'),
        'update': ('idle', 'select'),
    }
    edges = rising(trace, 4)
    assert edges == [10+16*i for i in range(43)]
    assert all(t.oe == 0x3c and not t.driven & 16 for t in trace[2:])
    assert all(trace[i].driven & 8 for i in edges[:5])
    state = 'reset'
    bits = []
    for i in edges[5:]:
        tms = bool(trace[i].driven & 8)
        assert all(bool(t.driven & 8) == tms for t in trace[i-8:i+8])
        if state == 'shift':
            bits.append((trace[i].bus >> 1) & 1)
        state = transitions[state][tms]
    assert state == 'idle' and len(bits) == 32
    for i in edges[:-1]:
        assert all(t.driven & 4 for t in trace[i:i+8])
        assert all(not t.driven & 4 for t in trace[i+8:i+16])
    assert all(t.driven & 4 for t in trace[edges[-1]:])
    return sum(bit << n for n,bit in enumerate(bits)), bool(trace[-1].driven & 32)


def test_scan(chip):
    chip.load('loaded/scan.chi', roles('scan', start=0, tdo=1, tck=2, tms=3, tdi=4, match=5))
    words = [0x1ba00477, 0x1aa00477, 0x1ba00475]
    chip.play('scans', [0]*8 + sum((scan_peer(w) for w in words), []))
    trace = chip.execute()['scans'][8:]
    decoded = [decode_scan(trace[i:i+744]) for i in range(0,len(trace),744)]
    assert decoded == list(zip(words, (True, False, True)))
    chip.report(idcodes=[f"{w:08x}" for w,_ in decoded], match=[m for _,m in decoded],
                rising_edges=43, period=16)


def uart_word(byte, stop=1):
    bits = [0] + [(byte >> bit) & 1 for bit in range(8)] + [stop]
    return [b for b in bits for _ in range(50)]


def test_uart(chip):
    chip.load('loaded/uart.chi', roles('uart', rx=0, tx=1), idle=1)
    # Wrong data and broken stop bit precede a valid 8N1 request.
    rx = [1]*12 + uart_word(0x52) + [1]*100 + uart_word(0x53, 0) + [1]*100
    start = len(rx)
    chip.play('uart', rx + uart_word(0x53) + [1]*600)
    trace = chip.execute()['uart']
    assert all(t.oe == 2 for t in trace)
    edge = next(i for i,t in enumerate(trace) if not t.driven)
    assert edge == start + 525 + 2
    reply = trace[edge:edge+500]
    bits = [int(bool(t.driven)) for t in reply[25::50]]
    assert len(bits) == 10 and bits[0] == 0 and bits[9] == 1
    byte = sum(bit << n for n,bit in enumerate(bits[1:9]))
    assert byte == 0xa6
    assert [int(bool(t.driven)) for t in trace[edge:]] == uart_word(byte) + [1]*(len(trace)-edge-500)
    chip.report(rx='53', tx=f'{byte:02x}', baud=1_000_000, clocks_per_bit=50,
                reply_after_start=edge-start, rejected=['52', 'low stop'])


def spi(inputs, byte, bits=8, gap=120):
    """Drive MSB first, change data on falling edges and sample on rising."""
    inputs.extend([0]*6)
    samples = []
    for n in range(bits):
        mosi = ((byte >> (7-n)) & 1) << 5 if n < 8 else 0
        inputs.extend([mosi]*6)
        samples.append(len(inputs))
        inputs.extend([mosi | 16]*6)
    inputs.extend([0]*6)
    end = len(inputs)
    inputs.extend([128]*gap)
    return samples, end


def test_identity(chip):
    chip.load('replay/spi_flash_rewrite.chi',
              roles('spi_flash_rewrite', cs=7, sclk=4, mosi=5, miso=6), idle=128)
    bus = [128]*10
    _, rejected = spi(bus, 0x9e, 16)
    samples, end = spi(bus, 0x9f, 16)
    # Abort a new command before the first response. The existing firmware
    # needs host intervention to re-arm capture after a partial byte.
    spi(bus, 0x9f, 4)
    chip.play('identity', bus)
    chip.frame(0x30000000, 128)
    chip.frame(RESUME, 128, expected=0xc0000000, mask=0xf0000000)
    again = [128]*10
    retry, _ = spi(again, 0x9f, 16)
    chip.play('retry', again)
    traces = chip.execute()
    data = traces['identity']
    assert all(not t.oe for t in data[:rejected])
    assert all(t.oe == (64 if samples[7]+8 <= i < end+2 else 0) for i,t in enumerate(data))
    for name, edges in [('identity',samples), ('retry',retry)]:
        trace = traces[name]
        assert all(trace[i].oe == 64 for i in edges[8:])
        value = sum(bool(trace[i].driven & 64) << (15-n) for n,i in enumerate(edges) if n>=8)
        assert value == 0xef and not trace[-1].oe
    chip.report(opcode='9f', response='ef', released_after_cs=2, other='9e',
                partial_bits=4, recovery='halt and resume')


def downstream(trace):
    # Decode on the downstream pads. An inactive enable is not a clock edge.
    assert all(t.oe & 7 == 7 for t in trace)
    selected = [i for i,t in enumerate(trace) if not t.driven & 4]
    edges = rising(trace, 1)
    if not selected:
        assert not edges and all(t.driven & 7 == 4 for t in trace)
        return None
    assert selected == list(range(2,104))
    assert edges == list(range(8,104,12))
    for edge in edges:
        assert all(t.driven & 1 for t in trace[edge:edge+6])
        assert all(not t.driven & 1 for t in trace[edge-6:edge])
        assert len({s.driven & 2 for s in trace[edge-6:edge+6]}) == 1
    assert all(t.driven & 7 == 4 for t in trace[104:])
    return sum(bool(trace[i].driven & 2) << (7-n) for n,i in enumerate(edges))


def guard_run(chip, transfers):
    bindings = roles('guard', cs=7, sclk=4, mosi=5, clock=0, data=1, select=2)
    bindings.update(roles('observer', cs=7, mark=3))
    chip.load('loaded/guard.chi', bindings, idle=128)
    bus, intervals = [128]*12, []
    for opcode, bits in transfers:
        begin = len(bus)
        _, stop = spi(bus, opcode, bits)
        intervals.append((begin,stop,opcode,bits))
    chip.play('guard', bus)
    trace = chip.execute()['guard']
    observed = []
    for begin,stop,opcode,bits in intervals:
        assert all(t.oe == 7 and t.driven == 4 for t in trace[begin+2:stop])
        tail = trace[stop:stop+120]
        assert all(t.oe in (7,15) for t in tail)
        marked = [i for i,s in enumerate(tail) if s.oe & 8]
        assert marked == list(range(2, 4 if bits < 8 else 5))
        assert all(tail[i].driven & 8 for i in marked)
        got = downstream(tail)
        assert got == (3 if opcode == 3 and bits == 8 else None)
        observed.append([f'{opcode:02x}', bits, got, len(marked)])
    return observed


def test_guard(chip):
    observed = guard_run(chip, [(2,8),(32,8),(159,8),(7,8),(3,7),(3,8),(2,8),(3,8)])
    chip.report(transactions=observed, select=[2,104], clock_rises=list(range(8,104,12)))


def test_sweep(chip):
    # Exhaust the one-byte policy at this single spacing and clock rate.
    observed = guard_run(chip, [(byte, 8) for byte in range(256)])
    forwarded = [byte for byte, _, got, _ in observed if got is not None]
    assert forwarded == ['03']
    chip.report(forwarded=forwarded, blocked=255)


def fault_oracle(seed, count):
    # Clock a separate 16-stage bit array twice per pulse (rise, fall).
    stages = [(seed >> i) & 1 for i in range(16)]
    result = []
    for _ in range(count):
        result.append(stages[7] == stages[15])  # high bit of XOR clear for threshold 127
        for _ in range(2):
            feedback = sum(stages[i] for i in (15,13,12,10)) % 2
            stages = [feedback] + stages[:-1]
    return ''.join('1' if hit else '0' for hit in result)


def test_fault(chip):
    seeds = (0x1234, 0x1234, 0xbeef)
    stimulus = [0]*8 + ([1]*4 + [0]*6)*16 + [1]*3 + [0]*8
    for i, seed in enumerate(seeds):
        if i:
            chip.reset()
        chip.load('loaded/fault.chi', roles('fault', probe=0, flag=1),
                  seed=seed, fault_threshold=127)
        chip.play(str(i), stimulus)
        chip.frame(0x30000000, expected=9, mask=15)  # sticky trigger and one violation
    traces = chip.execute()
    replies = []
    for i, seed in enumerate(seeds):
        trace = traces[str(i)]
        bits = ''.join(str(t.driven >> 1) for t in trace[14:174:10])
        assert bits == fault_oracle(seed, 16)
        replies.append(bits)
        # Four clocks just meet the contract. The last, three-clock pulse fails.
        assert all(t.oe == 2 and not t.uo & 128 for t in trace[14:173])
        assert trace[173].oe == 0 and all(t.uo & 128 for t in trace[173:])
        assert all(t.oe == 2 for t in trace[174:])
    assert traces['0'] == traces['1'] and replies[0] != replies[2]
    chip.report(seeds=[f'{s:04x}' for s in seeds], flags=replies, threshold=127,
                trigger=173, released_cycles=1, status_low_nibble=9)


def test_spacing(chip):
    results = {}
    for gap in (1, 2, 3):
        chip.load("basics/chain.chi", roles("chain", req=0, response=1))
        chip.play(str(gap), [0]*6 + [1]*gap + [0]*10)
    for label, samples in chip.execute().items():
        first = next((i for i, t in enumerate(samples) if t.oe), None)
        gap = int(label)
        assert first == (None if gap == 1 else 8 + gap)
        assert all(t.oe == t.driven == (2 if first is not None and i >= first else 0)
                   for i, t in enumerate(samples))
        results[label] = first
    chip.report(first_response=results)


def test_width(chip):
    chip.load("basics/width.chi", roles("loader_pulse", request=0, response=1))
    pins = [0]*6
    expected = []
    for width in (3, 4, 5, 3, 4):
        if width >= 4:
            expected.append(len(pins) + 4 + 2)  # previous run length, then synchronizer
        pins.extend([1]*width + [0])
    chip.play("pulses", pins + [0]*6)
    samples = chip.execute()["pulses"]
    assert [i for i, s in enumerate(samples) if i >= 8 and not s.oe] == expected
    assert all((s.uo >> 7) == (i >= expected[0]) for i, s in enumerate(samples))
    chip.report(releases=expected)
