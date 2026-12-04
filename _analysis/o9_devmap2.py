
import sys
sys.path.insert(0,".")
from capstone import *
from capstone.arm import *
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
img=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM); md.detail=True
def u32img(a):
    o=a-BASE
    if o<0 or o+4>len(img): return None
    return int.from_bytes(img[o:o+4],"little")
c,_=S.restore(img, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
def u32(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
    except Exception: return None
SLOT=0x409F8008; STRIDE=0xF0
def devaddr(v):
    if v is None: return False
    if 0xC0000000<=v<0xE0000000: return True
    if 0x20000000<=v<0x21000000: return True
    if 0x30000000<=v<0x30030000: return True
    if 0xF8000000<=v<0xFFFF0000: return True
    if 0xCF000000<=v<0xCF010000: return True
    if 0x30000000<=v<0x31000000: return True
    return False
def scan_fn(start, nbytes=0x600):
    out=[]
    code=bytes(uc.mem_read(start, nbytes))
    for ins in md.disasm(code, start):
        if ins.mnemonic=="ldr" or ins.mnemonic=="ldrh":
            ops=ins.operands
            if len(ops)==2 and ops[1].type==ARM_OP_MEM and ops[1].mem.base==ARM_REG_PC:
                tgt=ins.address+8+ops[1].mem.disp
                v=u32img(tgt)
                if devaddr(v) and v not in out: out.append(v)
    return out
print("%-4s %-12s %s" % ("n","主函数","通过字面量池引用的设备地址"))
for n in range(2,29):
    a=SLOT+n*STRIDE
    obj=u32(a+0x0C); vt=u32(obj) if obj else None
    main=u32((vt or 0)+8) if vt else None
    devs=scan_fn(main) if main else []
    print("%-4d 0x%08X   %s" % (n, main or 0, ", ".join("0x%08X"%v for v in devs[:8]) or "-"))
