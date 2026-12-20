#!/usr/bin/env python3
"""Draw compact digital timing diagrams from a complete pin-tests run."""
import argparse
import json
from html import escape
from pathlib import Path

INK, GREEN, RED, GRAY = '#142d43', '#00796b', '#b34022', '#445d71'


def samples(root, name):
    rows = (root / ('test_' + name) / 'pins.out').read_text().splitlines()
    return [tuple(int(x, 16) for x in row.split()) for row in rows]


def bit(trace, column, mask):
    return [int(bool(s[column] & mask)) for s in trace]


def diagram(out, title, note, origin, ticks, signals, labels=()):
    n = len(signals[0][1])
    height = 160 + 46*len(signals)
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1040 {height}" '
           f'width="1040" height="{height}" role="img">',
           f'<title>{escape(title)}</title><desc>{escape(note)}</desc>',
           '<rect width="100%" height="100%" fill="#fbfcf8"/>']

    def x(i):
        return round(196 + (i-origin)*810/n, 2)

    def text(a, b, s, size=17, color=INK, align='start', bold=False):
        weight = 'bold' if bold else 'normal'
        svg.append(f'<text x="{a}" y="{b}" text-anchor="{align}" font-family="DejaVu Sans,sans-serif" '
                   f'font-size="{size}" font-weight="{weight}" fill="{color}">{escape(str(s))}</text>')

    text(24, 36, title, 23, bold=True)
    text(24, 66, note, color=GRAY)
    text(24, 102, 'Clock sample', 16, GRAY)
    for tick in ticks:
        text(x(tick), 102, tick, 15, GRAY, 'middle')
        svg.append(f'<path d="M{x(tick)} 111 V{height-42}" stroke="#c8d4da" stroke-dasharray="3 4"/>')
    for j, (label, bits, color) in enumerate(signals):
        assert len(bits) == n
        low = 144 + 46*j
        text(24, low-4, label, 17, color)
        path = f'M{x(origin)} {low-24*bits[0]}'
        for i in range(1, n):
            if bits[i] != bits[i-1]:
                path += f' H{x(i+origin)} V{low-24*bits[i]}'
        path += f' H{x(origin+n)}'
        svg.append(f'<path d="{path}" fill="none" stroke="{color}" stroke-width="3"/>')
    for tick, label in labels:
        text(x(tick), height-17, label, 18, INK, 'middle', True)
    out.write_text('\n'.join(svg + ['</svg>']) + '\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('samples', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    out = args.output
    out.mkdir(parents=True, exist_ok=True)
    results = json.loads((args.samples / 'results.json').read_text())
    def active(case):
        image = results[case]["images"][0]
        return samples(args.samples, case)[14 + (image["frames"] + 1)*169:]

    def changes(rows, column, mask, high=True):
        values = bit(rows, column, mask)
        return [i for i in range(1, len(values)) if values[i] == high and values[i-1] != high]

    stream = active("bridge")
    edges = changes(stream, 1, 128)
    assert len(edges) == 256
    # Align two independent transfers by the rising edge of input CS.
    a, b = [stream[i-192:i+523] for i in edges[:2]]
    assert results["bridge"]["result"]["first_bytes"].startswith("c704")
    diagram(out / 'bridge.svg', 'SPI to UART   /   Two bytes from the same load',
            'CS rises at 0. Each UART symbol takes 50 clocks. Labels decode the first response, LSB first.',
            -192, [-180, -100, 0, *range(52, 503, 50)],
            [('C7   /   CS', bit(a, 1, 128), INK), ('SCLK', bit(a, 1, 16), INK),
             ('MOSI', bit(a, 1, 32), GREEN), ('04   /   CS', bit(b, 1, 128), GRAY),
             ('SCLK', bit(b, 1, 16), GRAY), ('MOSI', bit(b, 1, 32), RED),
             ('04   /   TX', bit(b, 3, 2), RED), ('C7   /   TX', bit(a, 3, 2), GREEN)],
            [(27+50*i, v) for i, v in enumerate(["start", *"11100011", "stop"])])

    events = active("intervene")
    marked = changes(events, 4, 8)
    hit = next(i for i in marked if not events[i+425][3] & 2)
    miss = next(i for i in marked if events[i+425][3] & 2)
    hit, miss = [events[i-132:i+520] for i in (hit, miss)]
    diagram(out / 'intervene.svg', 'Witness   /   Two A5 commands, different UART bit 7',
            'Both markers last three clocks. The admitted fault holds TX low for the last data symbol.',
            -132, [-100, -50, *range(0, 501, 50)],
            [('Input CS', bit(hit, 1, 128), INK), ('SCLK', bit(hit, 1, 16), INK),
             ('MOSI', bit(hit, 1, 32), INK), ('Mark enable', bit(hit, 4, 8), GRAY),
             ('TX   /   A5', bit(miss, 3, 2), GREEN), ('TX   /   25', bit(hit, 3, 2), RED)],
            [(25+50*i, v) for i, v in enumerate(["start", *"10100100", "stop"])])

    keyboard = results["keyboard"]["result"]
    start = keyboard["busy_clocks"]
    key = active("keyboard")[start:start+keyboard["frame_clocks"]]
    diagram(out / 'keyboard.svg', 'PS/2   /   Make code 1C',
            'Resolved open-drain wires. Sample at each falling clock. The first and last bits frame the byte.',
            0, keyboard["fall"], [('Request', bit(key, 1, 1), GRAY),
                                   ('Clock', bit(key, 1, 2), INK), ('Data', bit(key, 1, 4), GREEN)],
            list(zip(keyboard["fall"], keyboard["bits"])))

    variable = active("jitter")
    fire = changes(variable, 3, 4, False)[0] - 2
    first = max(i for i in changes(variable, 1, 128, False) if i < fire)
    window = variable[first-4:fire+110]
    diagram(out / 'jitter.svg', 'Command 03   /   Variable upstream timing',
            'Upstream CS rises at 0. The output clock runs for eight full periods on the second bus.',
            first-4-fire, list(range(-80, 101, 20)),
            [('CS in', bit(window, 1, 128), INK), ('Clock in', bit(window, 1, 16), INK),
             ('Data in', bit(window, 1, 32), INK), ('CS out', bit(window, 3, 4), GREEN),
             ('Clock out', bit(window, 3, 1), GREEN), ('Data out', bit(window, 3, 2), GREEN)])

    # Two consecutive full commands at the end of guard, 108 active + 120 idle.
    guard = samples(args.samples, 'guard')
    ok, denied = guard[-132:], guard[-360:-228]
    edges = results['guard']['result']['clock_rises']
    assert all(t[0] == 4 and (t[4] & 7) == 7 for t in ok + denied)
    assert all((t[3] & 7) == 4 for t in denied)
    diagram(out / 'guard.svg', 'Two separate SPI buses   /   One byte admitted',
            'Sample 0 is the upstream CS rise. Each tick is 20 ns. Read downstream data on clock rises.',
            -12, [-12, 0, *edges, 104, 120],
            [('Upstream CS', bit(ok, 1, 128), INK),
             ('Marker enable', bit(ok, 4, 8), GRAY),
             ('03   /   CS out', bit(ok, 3, 4), GREEN),
             ('03   /   Clock', bit(ok, 3, 1), GREEN),
             ('03   /   Data', bit(ok, 3, 2), GREEN),
             ('02   /   CS out', bit(denied, 3, 4), RED),
             ('02   /   Clock', bit(denied, 3, 1), RED)],
            [(i, int(bool(ok[i+12][3] & 2))) for i in edges])

    trace = samples(args.samples, 'pixel')[-32016:]
    pixel = results['pixel']['result']
    pos = pixel['first_rise'] + 7*pixel['period']
    bits = bit(trace[pos:pos+124], 3, 2)
    assert all(t[4] == 2 for t in trace[pos:pos+124])
    bad = bits.copy()
    bad[23:32] = [0]*9
    diagram(out / 'pixel.svg', 'Pixel   /   Last green bit and first red bit',
            'The lower row is a deliberate decoder control. Its first high falls between the two valid widths.',
            0, [0, 16, 23, 32, 62, 78, 94, 124],
            [('UIO 1', bits, GREEN), ('Mutated copy', bad, RED)],
            [(16, '1   /   640 ns'), (70, '0   /   320 ns')])

    # Last trial is followed by a 169-cycle host status transaction.
    fault = samples(args.samples, 'fault')[-169-179:-169]
    window = fault[156:]
    assert not fault[173][4] and fault[173][2] & 128
    diagram(out / 'fault.svg', 'Width monitor   /   One clock of release',
            'The final pulse lasts three clocks. At 173 the output goes high impedance and the trigger sets.',
            156, [156, 158, 162, 168, 171, 173, 174, 179],
            [('Probe', bit(window, 1, 1), INK), ('Flag enable', bit(window, 4, 2), GREEN),
             ('UO 7 trigger', bit(window, 2, 128), RED)], [(160, '4 clocks'), (169.5, '3 clocks')])

    scans = samples(args.samples, 'scan')[-3*744:]
    good, wrong = scans[514:714], scans[744+514:744+714]
    assert all(t[4] == 0x3c for t in good + wrong)
    diagram(out / 'scan.svg', 'JTAG   /   Final eight shifts and return to idle',
            'Samples relative to the request. The peer changes TDO on falling clocks. The last shift exits DR.',
            514, list(range(522, 714, 16)),
            [('TCK', bit(good, 3, 4), INK), ('TMS', bit(good, 3, 8), INK),
             ('1B   /   TDO', bit(good, 1, 2), GREEN), ('Match', bit(good, 3, 32), GREEN),
             ('1A   /   TDO', bit(wrong, 1, 2), RED), ('Match', bit(wrong, 3, 32), RED)],
            [(i, int(bool(good[i-514][1] & 2))) for i in range(538, 666, 16)])


if __name__ == '__main__':
    main()
