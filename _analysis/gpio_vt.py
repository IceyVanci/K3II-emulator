
# -*- coding: utf-8 -*-
"""gpio_vt.py - vtable 0x020D3C38 解剖 + 助手函数的 BL/vtable 引用。只读镜像。"""
import sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import numpy as np
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
IMG="_analysis/p0_image.bin"; BASE=0x02000000
data=open(IMG,"rb").read(); N=len(data)
words=np.frombuffer(data, dtype="<u4")
md=Cs(CS_ARCH_ARM, CS_MODE_ARM)
def rd32(a):
    o=a-BASE
    return int.from_bytes(data[o:o+4],"little") if 0<=o<=N-4 else None
def dis(a,b,label,annot=True):
    print("\n########## %s 0x%08X..0x%08X ##########" % (label,a,b))
    for ins in md.disasm(data[max(0,a-BASE):min(N,b-BASE)], a):
        s="  0x%08X  %-6s %-22s" % (ins.address,ins.mnemonic,ins.op_str)
        if annot and ins.mnemonic.startswith("ldr") and "pc" in ins.op_str and "#" in ins.op_str:
            t=ins.op_str.split("#")[1]; neg=t.startswith("-"); t=t.lstrip("-")
            try: imm=int(t.split("]")[0].strip(),0)
            except: imm=None
            if imm is not None:
                if neg: imm=-imm
                v=rd32(ins.address+8+imm)
                if v is not None: s+="   ; [0x%08X]=0x%08X" % (ins.address+8+imm, v)
        print(s)

# BL 索引
bl=collections.defaultdict(list)
for i in range(len(words)):
    w=int(words[i]); site=BASE+i*4
    if (w>>24)==0xEB:
        imm=w & 0xFFFFFF
        if imm & 0x800000: imm-=0x1000000
        bl[site+8+imm*4].append(site)
    elif (w>>24)==0xFA:
        imm=w & 0xFFFFFF
        if imm & 0x800000: imm-=0x1000000
        bl[site+8+imm*4+2].append(site)

FAM=[0x0202C83C,0x0202C85C,0x0202C874,0x0202C88C,0x0202C8A8,0x0202C8C0,0x0202C8E0,0x0202C8F8,
     0x02028B44,0x02028964,0x02026A48,0x0202C818,0x0202C81C,0x0202C82C,0x0202C834]
print("===== BL 调用点 =====")
for t in FAM:
    ss=sorted(bl.get(t,[]))
    print("  0x%08X : %d  站: %s" % (t,len(ss)," ".join("0x%08X"%s for s in ss[:16])))

print("\n===== vtable 0x020D3C38 =====")
for k in range(0,28):
    a=0x020D3C38+4*k; v=rd32(a)
    print("   +0x%02X  0x%08X: 0x%08X %s" % (k*4,a,v, "  <== 本文件助手" if v in FAM else ""))

print("\n===== 0x0202C83C.. 家族作为数据字出现（谁是 vtable 槽）=====")
for t in FAM:
    occ=[BASE+int(i)*4 for i in np.nonzero(words==np.uint32(t))[0]]
    print("  0x%08X : %d 处 %s" % (t,len(occ)," ".join("0x%08X"%a for a in occ[:8])))

if __name__=="__main__":
    j=sys.argv[1] if len(sys.argv)>1 else "all"
    if j in ("all","obj"):
        dis(0x0202CB80,0x0202CD00,"对象创建点 0x0202CC50 邻域")
        dis(0x0202FF40,0x0202FFD0,"0x0202FF94 邻域")
        dis(0x020320E0,0x02032160,"0x020320FC 邻域")
        dis(0x02048550,0x020485A0,"0x02048580 邻域")
        dis(0x022FE610,0x022FE670,"build B 前半 0x022FE650")
