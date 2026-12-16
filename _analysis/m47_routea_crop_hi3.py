import fitz
doc = fitz.open(r'F:\gfx100s-emulator\pentax\_analysis\refs\k-3-2.pdf')
p = doc[11]
pix = p.get_pixmap(matrix=fitz.Matrix(12, 12), clip=fitz.Rect(410, 30, 468, 75))
out = r'F:\gfx100s-emulator\pentax\_analysis\m47_routea_p12_callout_numbers_hi.png'
pix.save(out); print(out, pix.width, pix.height)