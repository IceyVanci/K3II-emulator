import sys, collections
sys.path.insert(0,".")
from capstone import *
from capstone.arm import *
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
img=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
c,_=S.restore(img, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
TB=0x409F8008; STR=0xF0
def u32(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
    except Exception: return None
md=Cs(CS_ARCH_ARM,CS_MODE_ARM); md.detail=True
def devaddr(v):
    if v is None: return False
    return (0xC0000000<=v<0xE0000000) or (0x20000000<=v<0x21000000) or (0x30000000<=v<0x31000000) or (0xF8000000<=v<0xFFFF0000) or (0xCF000000<=v<0xCF010000)
def scan(start,nbytes=0x300):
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
rows=[]
for n in range(90):
    a=TB+n*STR
    ent=u32(a+0x24)
    if not ent: continue
    obj=u32(a+0x0C); vt=u32(obj) if obj else None; main=u32(vt+8) if vt else None
    devs=scan(main) if main else []
    rows.append((n, ent, obj, vt, main, devs))
print("configured slots: %d" % len(rows))
print("%4s %-12s %-12s %-12s %s" % ("slot","entry","obj","main","dev literals"))
for n,ent,obj,vt,main,devs in rows:
    mark=""
    if n in (73,77,85): mark="  <<< has real events"
    print("%4d 0x%08X 0x%08X 0x%08X %s%s" % (n,ent,obj or 0,main or 0,",".join("0x%08X"%v for v in devs[:5]) or "-",mark))
