import fitz
doc = fitz.open(r'F:\gfx100s-emulator\pentax\_analysis\refs\k-3-2.pdf')
jobs = [
 (12, 'status_top_hi', 250, 35.5, 412, 50.5, 10),
 (12, 'status_bottom_hi', 250, 75.5, 412, 92, 10),
 (12, 'status_full_hi', 250, 34, 412, 92, 8),
 (13, 'liveview_full_hi', 45, 44, 168, 112, 8),
]
for pg, name, x0, y0, x1, y1, z in jobs:
    p = doc[pg-1]
    pix = p.get_pixmap(matrix=fitz.Matrix(z, z), clip=fitz.Rect(x0,y0,x1,y1))
    out = r'F:\gfx100s-emulator\pentax\_analysis\m47_routea_p%d_%s.png' % (pg, name)
    pix.save(out)
    print(out, pix.width, pix.height)