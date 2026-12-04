
import sys; sys.path.insert(0,r"_analysis")
from p6_lib import *
for a,n,lab in [(0x02D104F0,0x70,"0x2D1053E 1280x800"),(0x02EED050,0x60,"0x2EED074 1024x768"),(0x02A51BF0,0x60,"0x2A51C04 1280x720")]:
    print("=== %s ==="%lab)
    off=a-BASE
    for i in range(0,n,16):
        ch=IMG[off+i:off+i+16]
        print("%08X  %s  %s"%(a+i," ".join("%02X"%b for b in ch),"".join(chr(b) if 32<=b<127 else "." for b in ch)))
    print()
