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
    return (0xC0000000<=v<0xE0000000) or (0x20000000<=v<0x30000000) or (0x30000000<=v<0x31000000) or (0xF8000000<=v<0xFFFF0000) or (0xCF000000<=v<0xCF010000)
def scan(start,nbytes=0xC00):
    out=[]
    try: code=bytes(uc.mem_read(start,nbytes))
    except Exception: return out
    for ins in md.disasm(code,start):
        if ins.mnemonic in ("ldr","str","ldrh","strh","ldrb","strb") and len(ins.operands)>=2:
            m=ins.operands[1]
            if m.type==ARM_OP_MEM and m.mem.base==ARM_REG_PC:
                tgt=ins.address+8+m.mem.disp
                o=tgt-BASE
                if 0<=o<=len(img)-4:
                    v=int.from_bytes(img[o:o+4],"little")
                    if devaddr(v) and v not in out: out.append(v)
    return out
hits=collections.Counter()
rows=[]
for n in range(89):
    a=TB+n*STR
    if not u32(a+0x24): continue
    obj=u32(a+0x0C); vt=u32(obj) if obj else None; main=u32(vt+8) if vt else None
    devs=scan(main) if main else []
    rows.append((n,main,devs))
    for d in devs: hits[d]+=1
print("tasks whose main fn references device literals:")
for n,main,devs in rows:
    if devs: print("  slot %2d main=0x%08X  %s" % (n,main,",".join("0x%08X"%v for v in devs[:6])))
print("")
print("most referenced device addresses across task mains:")
for d,n in hits.most_common(15):
    print("   0x%08X  by %d tasks" % (d,n))
print("")
keyrng=[d for d in hits if 0x20A00000<=d<0x20D00000]
print("literals inside the 0x20A00000 key/GPIO block: %s" % ([hex(x) for x in keyrng] or "none"))
