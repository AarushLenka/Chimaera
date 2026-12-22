"""The film uses the architecture drawing's paper, ink and signal colors."""
from functools import lru_cache
from math import pi

import cairo

from timeline import WORK

W, H = 1920, 1080
LEFT, RIGHT = 96, 1824
PAPER, INK, MUTED = "f9fbf7", "142d43", "435d70"
GREEN, MINT, FOAM = "006b60", "8be4cd", "d6eee5"
RUST, GOLD, PEACH = "a63b17", "ffbe88", "f9e3d4"
RULE, SEA, DEEP = "bacdcf", "345366", "0b2131"


def ease(x):
    n = max(0, min(1, x))
    return n * n * (3 - 2 * n)


def ramp(x, a, b):
    return ease((x - a) / (b - a))


@lru_cache(None)
def rgb(color):
    return tuple(c / 255 for c in bytes.fromhex(color))


@lru_cache(None)
def layout():
    return cairo.ImageSurface.create_from_png(str(WORK / "layout.png"))


class Canvas:
    def __init__(self, dark=False):
        self.surface = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
        self.c = cairo.Context(self.surface)
        self.bg, self.fg, self.dim, self.line, self.good, self.hot = (
            (INK, PAPER, "c0d4da", SEA, MINT, GOLD) if dark else
            (PAPER, INK, MUTED, RULE, GREEN, RUST))
        self.rect(0, 0, W, H, self.bg)

    def color(self, name, alpha=1):
        self.c.set_source_rgba(*rgb(name), alpha)

    def rect(self, x, y, w, h, color, alpha=1):
        self.color(color, alpha)
        self.c.rectangle(x, y, w, h)
        self.c.fill()

    def path(self, points, color, width=3):
        self.color(color)
        self.c.set_line_width(width)
        self.c.move_to(*points[0])
        for p in points[1:]:
            self.c.line_to(*p)
        self.c.stroke()

    def dot(self, x, y, radius, color):
        self.color(color)
        self.c.arc(x, y, radius, 0, 2 * pi)
        self.c.fill()

    def label(self, x, y, title, size=36, color=None, align="left", bold=False,
              mono=False, limit=None):
        c = self.c
        self.color(color or self.fg)
        c.select_font_face("DejaVu Sans Mono" if mono else "DejaVu Sans",
                           cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if bold else 0)
        c.set_font_size(size)
        box = c.text_extents(title)
        left = x - box.x_advance * {"left": 0, "mid": .5, "end": 1}[align]
        top = y + .36 * size
        assert not limit or box.width <= limit, (title, box.width, limit)
        assert 52 < left + box.x_bearing < W - box.width - 52, (title, left, box.width)
        assert 30 < top + box.y_bearing < H - box.height - 30, (title, top, box.height)
        c.move_to(round(left), round(top))
        c.show_text(title)

    def image(self, x, y, width, height, zoom=1, focus=.5):
        pic = layout()
        c = self.c
        scale = max(width / pic.get_width(), height / pic.get_height()) * zoom
        c.save()
        c.rectangle(x, y, width, height)
        c.clip()
        c.translate(x + focus * (width - pic.get_width() * scale),
                    y + (height - pic.get_height() * scale) / 2)
        c.scale(scale, scale)
        c.set_source_surface(pic)
        c.get_source().set_filter(cairo.FILTER_BEST)
        c.paint()
        c.restore()

    def wave(self, values, x, y, width, height, color=None, stroke=7):
        # One horizontal interval per captured sample. A step is at its left edge.
        points = [(x, y - height * values[0])]
        for i, bit in enumerate(values):
            if bit != values[i - 1] and i:
                t = x + width * i / len(values)
                points.extend([(t, points[-1][1]), (t, y - height * bit)])
        points.append((x + width, points[-1][1]))
        self.path(points, color or self.good, stroke)

    def head(self, source, title):
        self.label(LEFT, 73, "Chimaera", 37, self.good, bold=True)
        self.label(RIGHT, 73, source, 32, self.dim, "end")
        self.rect(LEFT, 118, RIGHT - LEFT, 2, self.line)
        self.label(LEFT - 3, 201, title, 72, bold=True, limit=1730)

    def caption(self, cue):
        self.rect(0, 897, W, 183, DEEP)
        lines = cue.caption.split("/")
        assert len(lines) <= 2
        for i, line in enumerate(lines):
            self.label(W / 2, 982 + (i - (len(lines)-1)/2) * 61, line,
                       49, PAPER, "mid", limit=1710)

    def save(self, dest):
        self.surface.write_to_png(str(dest))
