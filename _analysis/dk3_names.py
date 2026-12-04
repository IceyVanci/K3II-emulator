
"""dk3: 在镜像里定位开关名串（4WOK/4WL/INFO/SMD/...）与引用它们的指针表。"""
import sys, os, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
BASE = 0x02000000
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, "p0_image.bin"), "rb").read()

def find_all(needle):
    out, i = [], 0
    while True:
        j = data.find(needle, i)
        if j < 0: return out
        out.append(j + BASE); i = j + 1

names = [b"4WOK", b"4WL", b"4WR", b"4WU", b"4WD", b"INFO", b"LIVE", b"SMD",
         b"AFAREA", b"AFMD", b"RAW/Fx", b"MODE", b"ERASE", b"GPS", b"ISO",
         b"AEL", b"PRV", b"MIC", b"HED", b"GREEN", b"AF", b"SWR", b"SWS",
         b"DISP", b"MENU", b"DOOR", b"FDL", b"RDL", b"SD1", b"SD2", b"XVAVSET"]
for n in names:
    hits = find_all(n)
    print("%-10s %s" % (n.decode("ascii", "replace"), " ".join("%08X" % h for h in hits[:12]) + (" ...+%d" % (len(hits)-12) if len(hits) > 12 else "")))
