"""Resolved bus and serial peer controls. All indices are 50 MHz samples."""
from compiler import compile_source
from link import ROOT
from loaded import downstream, roles, spi, uart_word

SENSOR = "replay/i2c_sensor.chi"
SDA, SCL = 16, 32


def write(bus, address, payload=None, low=65, high=60):
    acks = []
    bus.extend([SCL]*high)
    for byte in ([address] if payload is None else [address, payload]):
        for n in reversed(range(8)):
            data = SDA if byte >> n & 1 else 0
            bus.extend([data]*low + [data | SCL]*high)
        bus.extend([SDA]*low)
        acks.append(len(bus))
        bus.extend([48]*high)
    bus.extend([0]*low + [SCL]*high + [48]*250)
    return address, payload, high, acks, len(bus)


def check_writes(chip, bus, windows, sensor=True):
    chip.play("writes", bus)
    trace = chip.execute()["writes"]
    # Every requested high must actually occur. Thus fixed-size windows
    # bound progress and a stuck-low clock fails even without a timeout.
    assert all(t.oe in (0, SDA) and not t.driven and (t.bus & SCL) == (v & SCL)
               and not t.uo & 128 for v, t in zip(bus, trace))
    releases = []
    for address, payload, high, acks, stop in windows:
        for i, start in enumerate(acks):
            ack = address == 0x84
            end = start + high
            assert all(t.bus == (32 if ack else 48) and t.oe == (16 if ack else 0)
                       for t in trace[start:end])
            offset = next(j for j, t in enumerate(trace[end:end+60]) if not t.oe)
            assert all(t.oe == 0 for t in trace[end+offset:end+60])
            # Delay also applies on the second byte if it equals the address.
            delayed = sensor and (i == 0 or payload == 0x84)
            assert offset == ((4 if delayed else 2) if ack else 0)
            if ack:
                releases.append(offset)
        assert all(t.bus == 32 and not t.oe for t in trace[stop-250-high:stop-250])
        assert all(t.bus == 48 and not t.oe for t in trace[stop-250:stop])
    return releases


def sensor(chip):
    chip.load(SENSOR, roles("i2c_sensor", sda=4, scl=5), idle=48, seed=0xace1)


def test_sensor(chip):
    sensor(chip)
    bus = [48]*250
    windows = [write(bus, 0x86), write(bus, 0x85), write(bus, 0x84, 0x5a),
               write(bus, 0x84, 0x5a, 250, 250)]
    release = check_writes(chip, bus, windows)
    assert release == [4, 2, 4, 2]
    chip.report(write="84 5a", nack=["86", "85"], khz=[400, 100], release=release)


def test_stuck(chip):
    # Regression fixture only. Reintroduce the missing release and observe
    # actual clock ownership, without delivering a fabricated rising edge.
    original = (ROOT / "compiler/examples" / SENSOR).read_text()
    original = original.replace("mutation delay_response", """mutation stretch_response for i2c_sensor {
    when address == 0x84
    hold scl low for 2 cycles
}

mutation delay_response""")
    chip.program = compile_source(original, clock_hz=50_000_000, fault_seed=0xace1,
                                  bindings={"i2c_sensor.sda": "uio4", "i2c_sensor.scl": "uio5"})
    chip.idle = 48
    for frame in chip.program.packed_program.loader_frames:
        chip.frame(frame, 48)
    bus = [48]*250
    _, _, _, (ack,), _ = write(bus, 0x84)
    chip.play("stuck", bus[:ack+60] + [48]*500)
    trace = chip.execute()["stuck"]
    assert sum(bool(t.bus & SCL) for t in trace[ack-125:ack-65]) == 3
    assert all(not t.bus & SCL and t.oe & SCL for t in trace[ack:])
    chip.report(negative_control="hold without release", ack_high=0, stuck_after=500)


def test_sensor_all(chip):
    sensor(chip)
    bus = [48]*250
    windows = [write(bus, 0x84, data) for data in range(256)]
    release = check_writes(chip, bus, windows)
    assert len(release) == 512
    chip.report(acks=len(release), stops=len(windows), offsets=sorted(set(release)))


def test_address_all(chip):
    chip.load("basics/i2c_ack.chi", roles("i2c_ack", sda=4, scl=5), idle=48)
    bus = [48]*250
    windows = [write(bus, byte) for byte in range(256)]
    assert check_writes(chip, bus, windows, sensor=False) == [2]
    chip.report(address_direction_bytes=256, ack=["84"])


def uart_trials(chip, exhaustive):
    chip.load("loaded/uart.chi", roles("uart", rx=0, tx=1), idle=1)
    requests = [1]*50
    expected = []
    starts, rates = [], []

    def request(byte, period=50, width=None, stop=1):
        begin = len(requests)
        if width is None:
            width = period
        requests.extend([0]*width + [1]*(period-width))
        for n in range(8):
            requests.extend([byte >> n & 1]*period)
        requests.extend([stop]*period + [1]*700)
        expected.append((begin, len(requests), byte, period, width, stop))

    for b in (range(256) if exhaustive else (0x52, 0x53)):
        request(b)
    for period in range(45, 56):
        request(0x53, period)
    for width in (range(1, 51) if exhaustive else (1, 24, 25, 26, 49, 50)):
        request(0x53, width=width)
    request(0x53, stop=0)
    request(0x53)
    chip.play("requests", requests)
    trace = chip.execute()["requests"]
    assert all(t.oe == 2 and not t.uo & 128 for t in trace)
    assert all(t.driven == 2 for t in trace[:50])
    for begin, end, byte, period, width, stop in expected:
        tx = [t.driven >> 1 for t in trace[begin:end]]
        reply = byte == 0x53 and stop and width >= 26 and 48 <= period <= 52
        if reply:
            assert tx == [1]*527 + uart_word(0xa6) + [1]*(end-begin-1027)
            if period == width:
                rates.append(period)
            if period == 50:
                starts.append(width)
        else:
            assert all(tx), (byte, period, width, stop)
    chip.report(requests=len(expected), rx="53", tx="a6", intact_periods=sorted(set(rates)),
                accepted_starts=sorted(set(starts)), reply_offset=527)


def test_start(chip):
    uart_trials(chip, False)


def test_uart_all(chip):
    uart_trials(chip, True)


def identity(chip):
    chip.load("replay/spi_flash_rewrite.chi",
              roles("spi_flash_rewrite", cs=7, sclk=4, mosi=5, miso=6), idle=128)


def check_identity(trace, edges, stop):
    first = edges[7] + 9
    assert all(s.oe == 64 for s in trace[first:stop+2])
    assert not trace[first-1].oe and not trace[stop+2].oe
    got = sum(bool(trace[i].driven & 64) << (7-j) for j, i in enumerate(edges[8:]))
    assert got == 0xef
    for j, edge in enumerate(edges[8:]):
        assert all(s.driven == (64 if (0xef >> (7-j)) & 1 else 0)
                   for s in trace[edge-3:edge+9])


def test_identity_all(chip):
    identity(chip)
    bus = [128]*10
    windows = []
    for command in range(256):
        begin = len(bus)
        edges, end = spi(bus, command, 16)
        windows.append((begin, edges, end))
    chip.play("commands", bus)
    trace = chip.execute()["commands"]
    for command, (begin, edges, stop) in enumerate(windows):
        if command == 0x9f:
            check_identity(trace, edges, stop)
        else:
            assert all(not t.oe for t in trace[begin:stop+120])
    chip.report(opcodes=256, driven={"9f": "ef"})


def test_aborts(chip):
    identity(chip)
    bus = [128]*10
    windows = []
    for n in range(17):
        for high in ([False, True] if n else [False]):
            begin = len(bus)
            edges, stop = spi(bus, 0x9f, n, gap=0)
            if high:
                del bus[-6:]
                stop -= 6
            # Deassert with or without delivering the last falling edge.
            gap = 500 if n == 9 and not high else 40
            bus.extend([128 | (16 if high else 0)]*6 + [128]*(gap-6))
            retry, end = spi(bus, 0x9f, 16, gap=40)
            windows.append((n, high, begin, edges, stop, gap, retry, end))
    chip.play("truncated", bus)
    trace = chip.execute()["truncated"]
    offsets = []
    for n, high, begin, edges, stop, gap, retry, end in windows:
        release = next(i for i, t in enumerate(trace[stop:stop+gap]) if not t.oe)
        assert release <= 36
        offsets.append(release)
        assert all(not t.oe for t in trace[stop+release:retry[7]+9])
        if n < 8 or (n == 8 and high):
            assert all(not t.oe for t in trace[begin:stop])
        else:
            assert all(t.oe == (64 if i >= edges[7]+9 else 0)
                       for i, t in enumerate(trace[begin:stop+release], begin))
        for j, edge in enumerate(edges[8:]):
            assert trace[edge].driven == (64 if (0xef >> (7-j)) & 1 else 0)
        check_identity(trace, retry, end)
    chip.report(truncations=len(windows), release_offsets=offsets,
                max_release=max(offsets), successful_retries=len(windows))


def test_gaps(chip):
    pins = roles("guard", cs=7, sclk=4, mosi=5, clock=0, data=1, select=2)
    pins.update(roles("observer", cs=7, mark=3))
    chip.load("loaded/guard.chi", pins, idle=128)
    bus = [128]*12
    windows = []

    def send(code, length, gap):
        begin = len(bus)
        bus.extend([0]*6)
        for bit in reversed(range(length)):
            data = (code >> bit & 1) << 5
            bus.extend([data]*6 + [data | 16]*6)
        bus.extend([0]*6)
        stop = len(bus)
        bus.extend([128]*gap)
        windows.append((begin, stop, gap, length, code))

    send(0x03ff, 16, 120)
    send(0x02ff, 16, 120)
    for gap in (5, 31, 32, 33):
        send(1, 7, gap)
        send(128, 8, 120)
    for gap in (111, 112, 113):
        send(3, 8, gap)
        send(3, 8, 120)
    chip.play("limits", bus)
    trace = chip.execute()["limits"]
    observed = []
    for begin, stop, gap, length, code in windows:
        assert all(t.oe == 7 and t.driven == 4 for t in trace[begin+2:stop])
        tail = trace[stop:stop+gap]
        assert all(t.oe in (7, 15) for t in tail)
        marks = [i for i, t in enumerate(tail) if t.oe & 8]
        assert marks in ([2, 3], [2, 3, 4]) and all(tail[i].driven & 8 for i in marks)
        if length == 7:
            assert marks == [2, 3]
        if code == 3:
            assert marks == [2, 3, 4]
        observed.append(downstream(tail))
    assert observed == [3, None, None, 3, None, None, None, None, None, None] + [3]*6
    chip.report(long_selection=observed[:2], partial_idle=[5, 31, 32, 33],
                following_80=observed[3:10:2], full_idle=[111,112,113], full=observed[10:])
