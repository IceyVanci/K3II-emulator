
"""找谁调 0x0209C02C（CMatrixSwitchService::poll）。"""
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
def u32(a): return int.from_bytes(IMG[a-BASE:a-BASE+4],"little")
TARGETS={"poll 0x0209C02C":0x0209C02C, "sample 0x0209BFE8":0x0209BFE8}
for label,t in TARGETS.items():
    bls=[]
    for a in range(BASE,BASE+N-4,4):
        w=u32(a)
        if (w>>24)&0x0F==0x0B:
            imm=w&0xFFFFFF
            if imm&0x800000: imm-=0x1000000
            if a+8+(imm<<2)==t: bls.append(a)
    pat=struct.pack("<I",t); pt=[]; k=0
    while True:
        j=IMG.find(pat,k)
        if j<0: break
        pt.append(BASE+j); k=j+1
    print("%s: BL %d 个 %s" % (label, len(bls), [("0x%08X"%x) for x in bls[:8]]))
    print("        指针 %d 个 %s" % (len(pt), [("0x%08X"%x) for x in pt[:8]]))
