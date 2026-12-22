"""One scene clock per caption. Fractional time drives annotations only."""
from textwrap import dedent

from art import (Canvas, DEEP, FOAM, GOLD, GREEN, INK, LEFT, MINT, MUTED,
                 PAPER, PEACH, RIGHT, RULE, RUST, SEA, ease, ramp)
from timeline import ROOT


def snippet(filename, keyword):
    text = (ROOT / f"compiler/examples/loaded/{filename}.chi").read_text()
    lines = text.splitlines()
    index, = [i for i, s in enumerate(lines) if s.strip().startswith(keyword)]
    return dedent("\n".join(lines[index:index + 4])).splitlines()


SHIFT = snippet("bridge", "state bit0 {")
FLIP = snippet("intervene", "mutation inject")
assert SHIFT[1].strip() == "shift_out payload to tx" and FLIP[2].strip() == "flip bits 0x80 in payload"


def hexbyte(x):
    return f"{x:02X}"


def uart(p, trace, packet, x, y, w, highlight=-1, labels=True, cursor=None):
    data = trace.tx[packet.cs + 2:packet.cs + 502]
    for j, value in enumerate(data[25::50]):
        hot = j == highlight
        left = x + j * w
        if hot:
            p.rect(left, y - 135, w, 165, PEACH if p.bg == PAPER else SEA)
        p.rect(left, y - 133, 2, 158, p.line)
        if labels:
            name = ("Start" if not j else "Stop" if j == 9 else f"b{j-1}")
            p.label(left + w/2, y - 173, name, 31, p.dim, "mid")
        p.label(left + w/2, y - 104, str(value), 47, p.hot if hot else p.fg, "mid", True, True)
    p.rect(x + 10*w, y-133, 2, 158, p.line)
    p.wave(data, x, y, 10*w, 53)
    if cursor is not None:
        k = min(499, int(500 * cursor))
        u = x + (k + .5) * w / 50
        p.rect(u - 2, y - 63, 4, 84, p.hot)
        p.dot(u, y - 53 * data[k], 11, p.hot)


def replies(p, t, bridge, fault, lost):
    p.head("Pin simulation    /    UART TX    /    1 Mbaud", "Which 25 was injected?")
    p.label(LEFT, 315, "SPI input", 33, p.dim)
    p.label(RIGHT, 315, "UART", 33, p.dim, "end")
    for j, n in enumerate((1, 4)):
        a = fault.packets[n]
        y = 533 + j * 248
        p.label(LEFT, y - 119, f"#{n + 1:02}", 34, p.dim, mono=True)
        delay = 1 + j * .16
        p.label(LEFT, y - 34, hexbyte(a.rx) if t > delay else "?",
                88, p.hot if j == 0 and t > delay else p.fg, bold=True, mono=True)
        uart(p, fault, a, 344, y, 125, labels=j == 0, cursor=ramp(t, 0, .95) if t < 1 else None)
        p.label(RIGHT, y - 65, hexbyte(a.tx), 98, p.good, "end", True, True)


def arrow(p, a, b, y, color, progress=None):
    p.path([(a, y), (b, y)], color, 4)
    p.path([(b-15, y-13), (b, y), (b-15, y+13)], color, 4)
    if progress is not None:
        p.dot(a + (b - a) * progress, y, 10, p.hot)


def architecture(p, t, bridge, fault, lost):
    p.head("Architecture    /    Intervention program", "Two contexts share a table")
    p.label(LEFT, 359, "Host", 44, bold=True)
    p.label(LEFT, 432, "SPI", 38, p.dim)
    p.label(LEFT, 606, "Idle" if t > 1.72 else "Load" if t > 1 else "Ready", 42, p.good, bold=True)
    moving = ramp(t, 1.02, 1.72)
    arrow(p, 231, 383, 507, p.dim if t > 1.72 else p.good, moving if 1 < t < 1.72 else None)
    p.label(423, 337, "32 × 128 bits", 42, bold=True)
    rows = fault.descriptors
    assert len(rows) == 20
    for n in range(32):
        y = 394 + n * 11
        p.rect(423, y, 512, 9, FOAM if n < len(rows) else "e1e9e9")
        if n < moving * len(rows):
            for bit in range(128):
                if rows[n] & (1 << (127-bit)):
                    p.rect(423+bit*4, y, 4, 9, GREEN)
    p.label(423, 807, "20 rows in this image", 34, p.dim)
    for j in range(2):
        y = 433 + j * 240
        ready = t < 3 or j == 0
        color = p.good if ready else p.hot
        arrow(p, 957, 1077, y, color, ramp(t, 3.08, 3.38) if t >= 3 and ready else None)
        p.rect(1107, y - 88, 388, 169, FOAM if ready else PEACH)
        p.label(1141, y - 35, f"Context {j}", 42, bold=True)
        note = ("Gets row" if ready else "Waits") if t >= 3 else ("Convert" if not j else "Observe")
        p.label(1141, y + 34, note, 37, color)
        arrow(p, 1521, 1660, y, p.good, ramp(t, 2.12, 2.58) if 2 < t < 2.7 else None)
        p.label(1692, y - 38, "UIO 3" if j else "UIO 1", 35, p.dim)
        p.label(1692, y + 27, "Mark" if j else "TX", 42, p.good, bold=True)
    p.label(1107, 807, "Simultaneous requests" if t >= 3 else "Both read the SPI pins", 34, p.dim)


def code(p, t, bridge, fault, lost):
    p.head("Compiler    /    bridge.chi", "A shift mode was already in the layout")
    word = bridge.descriptors[4]
    p.label(LEFT, 326, "Row 4", 36, p.good, bold=True)
    p.label(390, 326, f"{word:032x}", 45, mono=True)
    p.rect(LEFT, 397, 1728, 55, SEA)
    for j in range(128):
        if word & (1 << (127-j)):
            p.rect(LEFT + j * 13.5, 397, 11.5, 55, MINT)
    p.rect(LEFT + 27, 382, 27, 9, GOLD)
    p.path([(136, 455), (136, 499), (200, 499)], GOLD, 4)
    p.label(228, 498, "Bits 125 and 124 select mode 2", 35, GOLD)
    p.rect(LEFT, 566, 1728, 282, DEEP)
    active = ramp(t, .62, 1.03)
    p.rect(LEFT, 642, 9, 58, MINT)
    p.rect(LEFT + 9, 642, 950 * active, 58, SEA)
    for j, line in enumerate(SHIFT):
        p.label(145, 607 + j * 64, line, 40, MINT if j == 1 else PAPER, mono=True)
    p.label(1762, 671, "Send bit 0, then shift right", 34, MINT, "end")


def bits(p, t, bridge, fault, lost):
    a = bridge.packets[0]
    p.head("Pin simulation    /    Separate time scales", "C7 changes bit order")
    x, w, y = 392, 141, 471
    span = a.cs - a.start
    scale = 10 * w / span
    p.label(LEFT, 306, "SPI", 46, bold=True)
    p.label(LEFT, 398, "MOSI", 35, p.dim)
    p.label(LEFT, 499, "Clock", 35, p.dim)
    tx_index = int(10 * ramp(t, 2, 2.91))
    for i, k in enumerate(a.edges):
        u = x + (k - a.start) * scale
        if 1 <= tx_index <= 8 and i == 8 - tx_index:
            p.rect(u-51, 268, 102, 79, PEACH)
        p.rect(u - 2, 361, 4, 174, RULE)
        p.label(u, 310, str(bridge.mosi[k]), 49, GREEN, "mid", True, True)
    p.wave(bridge.mosi[a.start:a.cs], x, y - 45, 10*w, 54)
    p.wave(bridge.clock[a.start:a.cs], x, y + 52, 10*w, 54, MUTED, 5)
    for i, k in enumerate(a.edges):
        u = x + (k - a.start) * scale
        p.dot(u, y - 45 - 54 * bridge.mosi[k], 10, RUST if t*8 >= i else INK)
    if t < 1:
        p.rect(x + ramp(t, 0, .94) * 10 * w - 2, 354, 4, 188, RUST)
    p.label(LEFT, 633, "UART", 46, bold=True)
    p.label(LEFT, 720, "8N1", 35, MUTED)
    p.label(LEFT, 794, "CS ↑ +2", 36, RUST, bold=True)
    uart(p, bridge, a, x, 808, w, 0 if 1 <= t < 2 else tx_index if 1 <= tx_index <= 8 else -1,
         cursor=ramp(t, 2, 2.91) if t >= 2 else None)


def change(p, t, bridge, fault, lost):
    p.head("Pin simulation    /    Aligned at CS rise", "Bit 0 starts at clock +52")
    for i, a in enumerate(bridge.packets[:2]):
        y = 520 + i * 264
        p.label(LEFT, y - 113, "SPI input", 33, MUTED)
        p.label(LEFT, y - 27, hexbyte(a.rx), 86, INK, bold=True, mono=True)
        uart(p, bridge, a, 373, y, 144, 1, labels=i == 0,
             cursor=.15 * ramp(t, .05, .58))


def sweep(p, t, bridge, fault, lost):
    p.head("Pin simulation    /    One 14-row program", "Every byte, in test order")
    order = {a.rx: i for i, a in enumerate(bridge.packets)}
    count = int(256 * ramp(t, 0, .92))
    p.label(LEFT, 410, f"{count}", 146, p.good, bold=True, mono=True)
    p.label(LEFT, 552, "of 256 matched", 49, bold=True)
    p.label(LEFT, 671, "RTL    1 load, 256 bytes", 42)
    p.label(LEFT, 747, "Functional gates    4 × 64", 41, p.hot if t > 1 else p.fg)
    for v in range(256):
        j = order[v]
        x, y = 795 + (v % 16) * 64, 297 + (v // 16) * 36
        if j < count:
            p.rect(x, y - 16, 58, 33, GOLD if count < 256 and j >= count-4 else MINT)
            p.label(x + 29, y, hexbyte(v), 28, INK, "mid", True, True)
        else:
            p.rect(x, y - 16, 58, 33, SEA)

def flip(p, t, bridge, fault, lost):
    a = fault.packets[1]
    p.head("Compiler    /    intervene.chi", "Context 0 can change bit 7")
    p.rect(LEFT, 301, RIGHT - LEFT, 282, INK)
    for i, line in enumerate(FLIP):
        p.label(141, 351 + i * 62, line, 40, GOLD if i == 2 else PAPER, mono=True)
    p.label(1768, 397, "Seed 0x1234", 37, MINT, "end")
    p.label(1768, 473, "Threshold 127", 37, MINT, "end")
    for i, value in enumerate((a.rx, a.tx)):
        x = LEFT + 996 * i
        show = not i or t >= .96
        p.label(x, 660, ("Before" if not i else "After") + (f"    {value:02X}" if show else ""),
                43, bold=True)
        for j, bit in enumerate(f"{value:08b}"):
            if not j:
                p.rect(x, 719, 79, 110, PEACH)
            p.label(x + j * 89 + 39, 772, bit if show else "·", 73, RUST if not j else INK,
                    "mid", True, True)
    arrow(p, 861, 1031, 771, RUST, ramp(t, .62, .96))


def mark(p, t, bridge, fault, lost):
    p.head("Pin simulation    /    UIO 3 output enable", "Context 1 saw the original byte")
    x, w = 691, 94
    p.label(LEFT, 314, "Transfer", 33, p.dim)
    p.label(313, 314, "SPI", 33, p.dim)
    p.label(491, 314, "UART", 33, p.dim)
    p.label(x, 306, "Clocks from CS rise", 33, p.dim)
    for j in range(12):
        k = j - 2
        u = x + w*j
        hot = 2 <= k <= 4
        p.rect(u, 408, w, 405, FOAM if hot else PAPER)
        p.rect(u, 408, 2, 405, GREEN if k == 0 else RULE)
        p.label(u + w/2, 366, f"{k:+}" if k else "0", 31, GREEN if hot else INK, "mid", hot, True)
    for j, n in enumerate((1, 4)):
        a = fault.packets[n]
        y = 543 + j * 204
        p.label(LEFT, y-45, f"#{n+1:02}", 43, MUTED, mono=True)
        p.label(303, y-45, hexbyte(a.rx), 71, RUST if not j else INK, bold=True, mono=True)
        p.label(492, y-45, hexbyte(a.tx), 71, INK, bold=True, mono=True)
        p.wave(fault.mark[a.cs-2:a.cs+10], x, y, 12*w, 78)
        p.label(x+12*w-26, y-66, "High" if a.ticks else "Released", 36,
                GREEN if a.ticks else MUTED, "end", True)
        if t >= 1:
            u = x + w*(4.5 + 2 * ramp(t, 1.14, 1.85))
            if (t < 2 and not j) or (t >= 2 and j):
                p.dot(u, y - (78 if a.ticks else 0), 15, RUST)
    p.label(LEFT, 828, "TX starts at +2", 36, MUTED)


def tally(p, t, bridge, fault, lost):
    p.head("Pin simulation    /    All 22 transfers", "16 markers, 13 changes")
    for j, name in enumerate(("SPI in", "Mark", "TX out")):
        p.label(LEFT, 390 + 129*j, name, 38, bold=True)
    count = int(ramp(t, 0, .76) * 22)
    for i, a in enumerate(fault.packets):
        x = 330 + 68*i
        if i >= count:
            p.rect(x-30, 352, 61, 340, "e2eaea")
            continue
        changed = a.tx != a.rx
        missed = a.ticks and not changed
        if t >= 1 and missed:
            p.rect(x - 32, 344, 65, 350, PEACH)
        p.label(x, 390, hexbyte(a.rx), 37, INK, "mid", a.ticks > 0, True)
        p.rect(x - 15, 516, 30, 5, MUTED)
        if a.ticks:
            p.dot(x, 518, 16, GREEN)
        p.label(x, 648, hexbyte(a.tx), 37, RUST if changed else INK, "mid", changed, True)
    p.rect(LEFT, 733, RIGHT - LEFT, 2, RULE)
    p.dot(119, 808, 15, GREEN)
    p.label(167, 808, "Original A5", 37)
    p.label(600, 808, "25", 41, RUST, bold=True, mono=True)
    p.label(696, 808, "Injected", 37)
    if t >= 1:
        p.label(RIGHT, 808, "3 marked A5s passed unchanged", 39, RUST, "end", True)


def lost_byte(p, t, bridge, fault, lost):
    p.head("Pin simulation    /    One time scale", "A6 arrives while TX is busy")
    a, b, c = lost.packets[2:]
    assert b.start == a.cs + 60 and c.start == b.cs + 550
    lo, hi = a.start-40, c.cs+550
    x, w = 336, 1484
    def at(k):
        return x + (k-lo) * w/(hi-lo)
    p.rect(at(b.start), 327, at(b.cs) - at(b.start), 371, PEACH)
    p.label(LEFT, 416, "SPI CS", 44, bold=True)
    p.label(LEFT, 612, "UART TX", 42, bold=True)
    p.wave(lost.cs[lo:hi], x, 455, w, 78, MUTED, 6)
    p.wave(lost.tx[lo:hi], x, 644, w, 78)
    for item in (a, b, c):
        u = (at(item.start) + at(item.cs)) / 2
        p.label(u, 297, hexbyte(item.rx), 54, RUST if item == b else INK, "mid", True, True)
        if item.tx is not None:
            left, right = at(item.cs + 2), at(item.cs+502)
            p.rect(left, 703, right-left, 5, GREEN)
            p.label((left+right)/2, 762, f"{item.tx:02X}", 56, GREEN, "mid", True, True)
    cursor = (at(a.start) + ramp(t, 0, .61) * (at(b.cs)-at(a.start)) +
              ramp(t, 1, 1.81) * (at(c.cs+502)-at(b.cs)))
    p.rect(cursor - 2, 350, 4, 336, RUST)
    p.label(RIGHT, 838, "No reply to A6", 37, RUST, "end", True)


def check(p, t, bridge, fault, lost):
    p.head("Decoder check    /    Edited copy", "One sample changes the result")
    a = bridge.packets[1]
    x, w = 542, 1270
    for j in range(2):
        data = bytearray(bridge.tx[a.cs + 52:a.cs + 102])
        changed = j and t >= .28
        if changed:
            data[25] ^= 1
        y = 471 + j * 270
        color = RUST if changed else GREEN
        p.label(LEFT, y - 115, "Edited copy" if j else "Recorded TX", 41, bold=True)
        p.label(LEFT, y - 27, "05" if changed else "04", 74, color, bold=True, mono=True)
        p.wave(data, x, y, w, 95, color, 6)
        p.dot(x + w*.51, y - 95 * data[25], 14, color)
    for j, name in ((0, "+52"), (25, "+77"), (49, "+101")):
        u = x + w * (j + .5) / 50
        p.label(u, 309, name, 36, RUST if j == 25 else MUTED, "mid", j == 25, True)
        p.rect(u - 1, 345, 2, 437, RUST if j == 25 else RULE, .55)
    p.label(LEFT, 835, "UART data bit 0", 37, MUTED)
    if t > .45:
        p.label(RIGHT, 835, "Rejected    /    SPI was 04", 42, RUST, "end", True)


def die(p, t, bridge, fault, lost):
    p.head("g7b    /    Top-level GDS routing", "One layout at 50 MHz")
    p.image(LEFT, 322, 1160, 478, 1 + .6 * (1 - ease(t / 1.04)), .63)
    p.label(1306, 360, "IHP CMOS5L", 46, bold=True)
    p.label(1306, 438, "8 × 4 tiles", 41, p.dim)
    p.label(1306, 559, "Extracted STA", 42, MINT, bold=True)
    p.label(1306, 652, "Setup   +0.354 ns", 41, mono=True)
    p.label(1306, 734, "Hold    +0.108 ns", 41, mono=True)
    p.label(LEFT, 848, "Simulation and layout evidence before fabrication", 32, p.dim)


def end(p, t, bridge, fault, lost):
    p.image(0, 0, 1920, 263, 1.12 - ease(t)*.12, .55)
    p.label(LEFT, 415, "Chimaera", 136, PAPER, bold=True)
    p.label(LEFT, 575, "Aarush Lenka", 60, MINT, bold=True)
    p.label(LEFT, 732, "github.com/AarushLenka/Chimaera", 59, PAPER, mono=True)
    p.label(LEFT, 817, "Pin lab    /    g7b-lab-v2    /    62c9b2f", 37, p.dim, mono=True)


def thumbnail(fault, destination):
    p = Canvas(True)
    p.image(0, 0, 1920, 228)
    p.label(LEFT, 338, "Chimaera", 69, MINT, bold=True)
    p.label(RIGHT, 338, "Aarush Lenka", 47, PAPER, "end")
    p.label(LEFT, 490, "Which 25 was injected?", 119, PAPER, bold=True)
    for j, n in enumerate((1, 4)):
        y = 758 + 186*j
        a = fault.packets[n]
        p.label(LEFT, y - 45, hexbyte(a.rx), 120, GOLD if not j else PAPER, bold=True, mono=True)
        arrow(p, 294, 457, y - 45, PAPER)
        p.label(523, y - 45, hexbyte(a.tx), 120, PAPER, bold=True, mono=True)
        p.wave(fault.mark[a.cs-2:a.cs+10], 823, y, 980, 94, MINT, 14)
    p.label(LEFT, 594, "SPI", 36, p.dim)
    p.label(523, 594, "UART", 36, p.dim)
    p.label(823, 594, "Simulated marker enable", 36, p.dim)
    p.save(destination)


SCENES = {"open": replies, "arch": architecture, "code": code, "bits": bits,
          "change": change, "sweep": sweep, "flip": flip, "mark": mark, "tally": tally,
          "lost": lost_byte, "check": check, "die": die, "end": end}
DARK = {"open", "code", "sweep", "die", "end"}
