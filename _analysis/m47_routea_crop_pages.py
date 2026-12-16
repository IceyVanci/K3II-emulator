# -*- coding: utf-8 -*-
"""m47 route-a survey: crop high-res manual screenshots for layout reading (temporary, not source)."""
import pathlib, sys
import fitz
from PIL import Image

REF = pathlib.Path(r'F:\gfx100s-emulator\pentax\_analysis\refs')
OUT = REF.parent  # _analysis
PDF = REF / 'k-3-2.pdf'
ZOOM = 4.0

# (pdf_page, name, x0,y0,x1,y1 in PDF points; page rect is 468x397)
CROPS = [
    (12, 'p12_status_annot', 230, 22, 468, 135),
    (12, 'p12_standby_trio', 28, 195, 250, 360),
    (13, 'p13_liveview_top', 40, 22, 250, 140),
    (14, 'p14_panels_all', 25, 25, 235, 260),
    (15, 'p15_selection_left', 25, 25, 245, 310),
    (15, 'p15_selection_right', 245, 25, 468, 310),
    (16, 'p16_playback_top', 20, 22, 468, 135),
    (17, 'p17_histogram', 245, 22, 468, 280),
    (12, 'p12_status_screen_hi', 250, 34, 412, 92),
    (13, 'p13_liveview_screen_hi', 45, 44, 168, 112),
    (15, 'p15_selection_screen_hi', 50, 250, 210, 310),
]

def main():
    doc = fitz.open(str(PDF))
    for pgno, name, x0, y0, x1, y1 in CROPS:
        pg = doc[pgno - 1]
        clip = fitz.Rect(x0, y0, x1, y1)
        pix = pg.get_pixmap(matrix=fitz.Matrix(ZOOM, ZOOM), clip=clip)
        out = OUT / ('m47_routea_%s.png' % name)
        pix.save(str(out))
        print(out.name, pix.width, pix.height)

if __name__ == '__main__':
    main()
