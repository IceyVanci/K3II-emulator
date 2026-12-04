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
    return (0xC0000000<=v<0xE0000000) or (0x20000000<=v<0x30000000) or (0x30000000<=v<0x31000000) or (0xF8000000<=v<0xFFFF0000)
def scan(start,nbytes):
    out=[]
    try: code=bytes(uc.mem_read(start,nbytes))
    except Exception: return out
    for ins in md.disasm(code,start):
        if ins.mnemonic in ("ldr","str") and len(ins.operands)>=2:
            m=ins.operands[1]
            if m.type==ARM_OP_MEM and m.mem.base==ARM_REG_PC:
                t=ins.address+8+m.mem.disp; o=t-BASE
                if 0<=o<=len(img)-4:
                    v=int.from_bytes(img[o:o+4],"little")
                    if devaddr(v) and v not in out: out.append(v)
    return out
print("slot 60 main 0x026DD2D0 dev literals:", [hex(x) for x in scan(0x026DD2D0,0xC00)]);
for a in (0x026C2550,0x026C2400,0x026C0000):
    print("0x%08X dev literals:" % a, [hex(x) for x in scan(a,0xC00)]);
print("")
print("=== 0x026C2550 (long-known display entry) first 0x40 ===")
for i in md.disasm(IMG:=img[a-BASE-0x0:] if False else bytes(uc.mem_read(0x026C2540,0x40)), 0x026C2540):
    print("%08X: %-8s %s"%(i.address," ".join("%02X"%b for b in i.bytes), i.mnemonic+" "+i.op_str))
