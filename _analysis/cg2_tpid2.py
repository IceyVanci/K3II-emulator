
"""按 ARM 编码精确找 mcr/mrc p15,0,Rt,c13,c0,3 / 4。"""
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
pats={
 "mrc p15,0,Rt,c13,c0,3 (读 TPIDRURO)": (0xFFFF0FFF,0xEE1D0F70),
 "mcr p15,0,Rt,c13,c0,3 (写 TPIDRURO)": (0xFFFF0FFF,0xEE0D0F70),
 "mrc p15,0,Rt,c13,c0,4 (读 TPIDRPRW)": (0xFFFF0FFF,0xEE1D0F90),
 "mcr p15,0,Rt,c13,c0,4 (写 TPIDRPRW)": (0xFFFF0FFF,0xEE0D0F90),
}
for name,(mask,val) in pats.items():
    out=[]
    for a in range(BASE,BASE+N-4,4):
        w=struct.unpack_from("<I",IMG,a-BASE)[0]
        if (w & mask)==val: out.append((a,(w>>12)&0xF))
    print("%s : %d 处"%(name,len(out)))
    for a,rt in out[:6]:
        print("   0x%08X  (Rt=r%d)"%(a,rt))
