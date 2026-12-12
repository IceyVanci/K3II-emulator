
import sys, os
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
raw = open(r"F:\gfx100s-emulator\pentax\_analysis\p0_image.bin","rb").read()
B=0x02000000
def rd(a):
    o=a-B; return int.from_bytes(raw[o:o+4],"little") if 0<=o<=len(raw)-4 else None
for a in (0x020210F4,0x020210F8,0x020210FC,0x02021100,0x020004FC,0x020004F8,
          0x022EC468,0x022EC46C,0x022EC470):
    print("0x%08X = 0x%08X" % (a, rd(a)))

