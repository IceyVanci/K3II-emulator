import sys
sys.path.insert(0, ".")
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from k3ii.ui.frame_cache import PageFrameCache

class FakeDrawer:
    PALETTE = {"white": 7, "black": 0, "grey": 10}
    def __init__(self, stride=24, row_h=1):
        self.stride, self.row_h, self.calls = stride, row_h, []
    def draw(self, text, col, line, lines=1, color=7, bg=0, clear=True):
        self.calls.append((text, col, line, lines, color, bg, clear))
        return bytes([ord(text[0]) & 0xFF if text else 0]) * (self.stride * self.row_h * 4)

ROWS_A = [("Title", "cyan", "black", False), ("One", "black", "white", True), ("Two", "grey", "black", False)]
ROWS_B = [("Title", "cyan", "black", False), ("One", "grey", "black", False), ("Two", "black", "white", True)]

a, da = PageFrameCache(24, 1), FakeDrawer()
fresh, d1, c1 = a.render(da, ROWS_A, page_key="p1")
print("fresh", d1, c1, len(fresh))
b, db = PageFrameCache(24, 1), FakeDrawer()
s1 = b.render(db, ROWS_A, page_key="p1")[0]
s2 = b.render(db, ROWS_B, page_key="p1")[0]
s3, d3, c3 = b.render(db, ROWS_A, page_key="p1")
print("s3", d3, c3, len(s3), s3 == fresh)
if s3 != fresh:
    for i in range(0, min(len(s3), len(fresh))):
        if s3[i] != fresh[i]:
            print("first diff at", i, "row", i // 96, "val", s3[i], fresh[i]); break
print("calls in b:", [c[0] for c in db.calls])
