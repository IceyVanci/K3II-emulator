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
def u32(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
    except Exception: return None
print("=== object chain from 0x40A027E8 ===")
a=0x40A027E8
for k in range(10):
    v=[u32(a+o) for o in (0,4,8,0xC,0x10,0x14,0x18,0x1C,0x20)]
    print("  0x%08X: " % a + " ".join("0x%08X"%(x or 0) for x in v))
    nx=u32(a+0x20)
    if not nx or nx==a or not (0x40000000<=nx<0x42000000): break
    a=nx
print("")
md=Cs(CS_ARCH_ARM,CS_MODE_ARM); md.detail=True
def devaddr(v):
    if v is None: return False
    return (0xC0000000<=v<0xE0000000) or (0x20000000<=v<0x21000000) or (0x30000000<=v<0x31000000) or (0xF8000000<=v<0xFFFF0000) or (0xCF000000<=v<0xCF010000)
def scan(start,nbytes):
    out=[]
    try: code=bytes(uc.mem_read(start,nbytes))
    except Exception: return out
    for ins in md.disasm(code,start):
        if ins.mnemonic in ("ldr","ldrh","str","strh") and len(ins.operands)>=2:
            m=ins.operands[1]
            if m.type==ARM_OP_MEM and m.mem.base==ARM_REG_PC:
                tgt=ins.address+8+m.mem.disp
                o=tgt-BASE
                if 0<=o<=len(img)-4:
                    v=int.from_bytes(img[o:o+4],"little")
                    if devaddr(v) and v not in out: out.append(v)
    return out
for start,tag in ((0x02544C00,"page 0x02544C00"),(0x0255E000,"page 0x0255E000"),(0x02560000,"page 0x02560000"),(0x0256B000,"page 0x0256B000"),(0x02131000,"page 0x02131000")):
    print("%-20s dev literals: %s" % (tag, ", ".join("0x%08X"%v for v in scan(start,0x400)) or "-"))
