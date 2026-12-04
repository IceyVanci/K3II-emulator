import sys
sys.path.insert(0,".")
from capstone import *
from capstone.arm import *
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM); md.detail=True
def devaddr(v):
    return (0xC0000000<=v<0xE0000000) or (0x20000000<=v<0x30000000) or (0x30000000<=v<0x31000000) or (0xF8000000<=v<0xFFFF0000) or (0xCF000000<=v<0xCF010000)
def scanrange(a,n):
    out={}
    try: code=IMG[a-BASE:a-BASE+n]
    except Exception: return out
    for ins in md.disasm(code,a):
        if ins.mnemonic in ("ldr","str","ldrh","strh","ldrb","strb") and len(ins.operands)>=2:
            m=ins.operands[1]
            if m.type==ARM_OP_MEM and m.mem.base==ARM_REG_PC:
                t=ins.address+8+m.mem.disp; o=t-BASE
                if 0<=o<=len(IMG)-4:
                    v=int.from_bytes(IMG[o:o+4],"little")
                    if devaddr(v): out.setdefault(v,[]).append(ins.address)
    return out
for lo,hi,tag in ((0x02700000,0x02720000,"display module 0x0270-0x0271"),):
    d=scanrange(lo,hi-lo)
    print("=== %s : %d distinct device literals ===" % (tag,len(d)))
    for v in sorted(d):
        print("   0x%08X  x%-3d  at %s" % (v,len(d[v]),[hex(x) for x in d[v][:5]]))
