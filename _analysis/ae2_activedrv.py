import sys
sys.path.insert(0,".")
from capstone import *
from capstone.arm import *
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
img=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
c,_=S.restore(img, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
md=Cs(CS_ARCH_ARM,CS_MODE_ARM); md.detail=True
def devaddr(v):
    if v is None: return False
    return (0xC0000000<=v<0xE0000000) or (0x20000000<=v<0x21000000) or (0x30000000<=v<0x31000000) or (0xF8000000<=v<0xFFFF0000) or (0xCF000000<=v<0xCF010000)
def scan(start,nbytes=0xC00):
    out=[]
    try: code=bytes(uc.mem_read(start,nbytes))
    except Exception: return out
    for ins in md.disasm(code,start):
        if ins.mnemonic in ("ldr","str","ldrh","strh") and len(ins.operands)>=2:
            m=ins.operands[1]
            if m.type==ARM_OP_MEM and m.mem.base==ARM_REG_PC:
                tgt=ins.address+8+m.mem.disp
                o=tgt-BASE
                if 0<=o<=len(img)-4:
                    v=int.from_bytes(img[o:o+4],"little")
                    if devaddr(v) and v not in out: out.append(v)
    return out
PNTS=[("## 73",0x02558024),("## 77",0x02560864),("## 85",0x0281E484),("## 68",0x026743B0),("## 2",0x0282097C)]
for tag,fn in PNTS:
    print("%s main=0x%08X dev literals: %s" % (tag,fn, ",".join("0x%08X"%v for v in scan(fn)) or "-"))
