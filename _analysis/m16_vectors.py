
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open(r"_analysis/p0_image.bin","rb").read(); BASE=0x02000000
names=["reset","undef","svc","prefetch","data","reserved","irq","fiq"]
print("向量目标（0x02000000 + 0x18 自带偏移）：")
for k in range(8):
    w=struct.unpack_from("<I", IMG, k*4)[0]
    tgt=struct.unpack_from("<I", IMG, 0x20+k*4)[0]
    print("  %-8s 向量@0x%08X = 0x%08X  → 目标 0x%08X" % (names[k], 0x02000000+k*4, w, tgt))
