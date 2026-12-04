
"""谁持有指向 0x40A02B28 的指针？（在 RAM 里找这个值）"""
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
nd=struct.pack("<I",0x40A02B28)
hits=[]
for base,size in [(0x40000000,0x00A00000),(0x02000000,0x0100F000)]:
    try: data=bytes(uc.mem_read(base,size))
    except Exception: continue
    i=0
    while True:
        j=data.find(nd,i)
        if j<0: break
        hits.append(base+j); i=j+1
print("指向 0x40A02B28 的指针：%d 处"%len(hits))
for h in hits[:20]:
    print("   0x%08X"%h)
    try:
        around=int.from_bytes(bytes(uc.mem_read(h-16,32)),"little")
        vals=[int.from_bytes(bytes(uc.mem_read(h-16+4*k,4)),"little") for k in range(8)]
        print("      附近: "+" ".join("%08X"%v for v in vals))
    except Exception: pass
