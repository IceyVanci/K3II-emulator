
import sys, re, struct
sys.path.insert(0,".")
from capstone import *
from k3ii.engine import snapshot as S
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
def img32(a):
    o=a-BASE
    return struct.unpack_from("<I",IMG,o)[0] if 0<=o<=N-4 else None
def u32(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
    except Exception: return None
def u8(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,1)),"little")
    except Exception: return None
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
sigs=[]
for a in range(BASE,BASE+N-16,4):
    w0=img32(a); w1=img32(a+4); w2=img32(a+8); w3=img32(a+12)
    if w0 is None: continue
    if (w0 & 0x0F7F0000)!=0x051F0000: continue     # ldr r0,[pc,#imm]
    if ((w0>>12)&0xF)!=0: continue
    if w1!=0xE92D4010: continue                    # push {r4,lr}
    if w2!=0xE5900000: continue                    # ldr r0,[r0]
    if w3!=0xE3100001: continue                    # tst r0,#1
    sigs.append(a)
print("singleton-getter signature sites: %d"%len(sigs))
rows=[]
for a in sigs:
    ins=list(md.disasm(bytes(IMG[a-BASE:a-BASE+0x70]),a))
    last=None
    for i in ins:
        if i.mnemonic=="ldr" and "[pc" in i.op_str:
            m=re.search(r"#(0x[0-9a-fA-F]+|\d+)",i.op_str)
            if m:
                d=int(m.group(1),16) if m.group(1).startswith("0x") else int(m.group(1))
                last=i.address+8+((d) if (i.op_str.find('-')<0) else -d)
        if i.mnemonic=="bx" and "lr" in i.op_str: break
        if i.mnemonic=="pop" and "pc" in i.op_str: break
    obj=img32(last) if last else None
    rows.append((a,last,obj))
for a,last,obj in rows:
    tag=""
    if 0x02660000<=a<0x02680000: tag="  <-- LVS"
    print("  getter 0x%08X  obj=0x%08X%s"%(a,obj or 0,tag))
print("")
print("=== LVS-region singletons detail ===")
for a,last,obj in rows:
    if not (0x02660000<=a<0x02680000): continue
    if not obj: continue
    print("  getter 0x%08X obj=0x%08X : [AC8C]=0x%08X byte[ACAD]=%s [9758]=0x%08X byte[D258]=%s"%(
        a,obj,u32(obj+0xAC8C) or 0,u8(obj+0xACAD),u32(obj+0x9758) or 0,u8(obj+0xD258)))
