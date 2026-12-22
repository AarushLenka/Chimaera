"""Rasterize only top-level routing from the frozen layout, in die coordinates."""
from hashlib import sha256
import cairo
import gdstk

from evidence import GDS, GDS_SHA
from timeline import WORK


def render():
    if sha256(GDS.read_bytes()).hexdigest() != GDS_SHA:
        raise ValueError("Unexpected GDS")
    top, = gdstk.read_gds(GDS).top_level()
    assert top.name == "tt_um_chimaera"
    (x, y), (w, h) = top.bounding_box()
    assert (x, y) == (0, 0) and abs(w - 1724.16) < .001 and abs(h - 710.64) < .001
    width = 4096
    scale = width / w
    surface = cairo.ImageSurface(cairo.FORMAT_RGB24, width, round(h * scale))
    ctx = cairo.Context(surface)
    ctx.set_source_rgb(.036, .102, .155)
    ctx.paint()
    ctx.translate(0, h * scale)
    ctx.scale(scale, -scale)
    for layer, color in [(8, (.23, .45, .60)), (10, (.19, .67, .64)),
                         (30, (.67, .92, .81)), (50, (.99, .71, .41))]:
        ctx.set_source_rgb(*color)
        polys = top.get_polygons(depth=0, include_paths=True, layer=layer, datatype=0)
        print(layer, len(polys), flush=True)
        assert polys
        for polygon in polys:
            points = polygon.points
            ctx.move_to(*points[0])
            for point in points[1:]:
                ctx.line_to(*point)
            ctx.close_path()
            ctx.fill()
    surface.write_to_png(str(WORK / "layout.png"))


if __name__ == "__main__":
    render()
