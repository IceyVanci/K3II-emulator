
"""找 0x02024308 的调用者——下一轮的第一件事，顺手做了。"""
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
def u32(a): return int.from_bytes(IMG[a-BASE:a-BASE+4],"little")
t=0x02024308
bls=[]
for a in range(BASE,BASE+N-4,4):
    w=u32(a)
    if (w>>24)&0x0F==0x0B:
        imm=w&0xFFFFFF
        if imm&0x800000: imm-=0x1000000
        if a+8+(imm<<2)==t: bls.append(a)
print("0x%08X 的 BL 调用者: %d 个"%(t,len(bls)))
for a in bls: print("   0x%08X"%a)
pat=struct.pack("<I",t); pt=[]; k=0
while True:
    j=IMG.find(pat,k)
    if j<0: break
    pt.append(BASE+j); k=j+1
print("指针引用: %d 个 %s"%(len(pt),[("0x%08X"%x) for x in pt[:10]]))
