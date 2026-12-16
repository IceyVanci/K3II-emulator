import fitz
doc = fitz.open(r'F:\gfx100s-emulator\pentax\_analysis\refs\k-3-2.pdf')
jobs = [
 (21, 'menu_page_hi', 20, 25, 468, 330, 3.0),
 (16, 'playback_select_hi', 20, 56, 240, 130, 6.0),
 (16, 'detailed_still_hi', 240, 25, 468, 100, 5.0),
]
for pg, name, x0, y0, x1, y1, z in jobs:
    p = doc[pg-1]
    pix = p.get_pixmap(matrix=fitz.Matrix(z, z), clip=fitz.Rect(x0,y0,x1,y1))
    out = r'F:\gfx100s-emulator\pentax\_analysis\m47_routea_p%d_%s.png' % (pg, name)
    pix.save(out)
    print(out, pix.width, pix.height)