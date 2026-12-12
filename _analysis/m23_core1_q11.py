
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
raw = open(r"F:\gfx100s-emulator\pentax\_analysis\p0_image.bin","rb").read(); B=0x02000000
def rd(a):
    o=a-B; return int.from_bytes(raw[o:o+4],"little") if 0<=o<=len(raw)-4 else None
for a in range(0x020214E0, 0x02021510, 4):
    print("0x%08X = 0x%08X" % (a, rd(a)))

