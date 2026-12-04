
"""核实 0x20000000 区块的真实身份：镜像里到底怎么称呼它。"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
needles=[b"CProLvdsUnit", b"CProRasterBufferUnit", b"IO_PRO.LVDS", b"LVDSTRG",
         b"IO_PRO", b"IO_B2Y", b"CColorProcessDriver", b"CImaging"]
for n in needles:
    hits=[]; k=0
    while True:
        j=IMG.find(n,k)
        if j<0: break
        hits.append(j); k=j+1
        if len(hits)>=6: break
    print("%-24s 出现 %s" % (n.decode(), [("0x%08X"%(BASE+x)) for x in hits][:5] or "无"))
print("")
print("=== 0x20000000 附近被当成 banner 的字符串 ===")
for a in (0x24C4FE4,0x24C4FE9,0x24C5338,0x24C5341):
    off=a-BASE
    s=IMG[off:off+48].split(b"\x00")[0]
    try: t=s.decode("ascii","replace")
    except Exception: t="?"
    print("   0x%08X: %r"%(a,t))
