
"""看 0x020D5114 / 0x020D5124 / 0x020D0AE0 这些「第二字」指向什么。"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def u32(a): return int.from_bytes(IMG[a-BASE:a-BASE+4],"little")
for a in (0x020D0FD8, 0x020D5114, 0x020D5124, 0x020D5134, 0x020D0AE0, 0x020D03DC, 0x020D0F34):
    ws=[u32(a+i*4) for i in range(6)]
    tag=""
    if all(0x02000000 <= w < 0x03000000 for w in ws[:3]): tag="  (全是指针)"
    print("0x%08X: %s%s"%(a, " ".join("%08X"%w for w in ws), tag))
print("")
print("=== 若 0x020D5114 是 vtable，它指向的函数 ===")
for a in (0x020D5114, 0x020D5124):
    ws=[u32(a+i*4) for i in range(8)]
    print("  0x%08X -> %s"%(a," ".join("%08X"%w for w in ws)))
