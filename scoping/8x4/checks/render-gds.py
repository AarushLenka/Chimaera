import pya
lv = pya.LayoutView()
lv.load_layout("/work/submission/gds/tt_um_chimaera.gds", 0)
lv.max_hier()
lv.timer()
lv.zoom_fit()
lv.save_image("/work/scoping/8x4/runs/gds-preview.png", 2400, 1000)
print("RENDER_DONE")
