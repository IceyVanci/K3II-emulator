
import sys, re, struct
sys.path.insert(0,".")
from capstone import *
from k3ii.engine import snapshot as S
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
def u32(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
    except Exception: return None
def u8(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,1)),"little")
    except Exception: return None
def img32(a):
    o=a-BASE
    if 0<=o<=N-4: return struct.unpack_from("<I",IMG,o)[0]
    return None
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
def pnum(s):
    m=re.search(r"#(0x[0-9a-fA-F]+|\d+)",s)
    if not m: return None
    return int(m.group(1),16) if m.group(1).startswith("0x") else int(m.group(1))
print("=== 0x026FB838 (gate query) ===")
for i in md.disasm(bytes(IMG[0x026FB838-BASE:0x026FB838-BASE+0x50]),0x026FB838):
    print("   0x%08X  %-8s %s"%(i.address,i.mnemonic,i.op_str))
print("")
# find singleton getters in LVS region: pattern ldr r0,[pc]; push; ldr r0,[r0]; tst r0,#1
print("=== candidate singleton getters in 0x02660000-0x02680000 ===")
seen=0
for a in range(0x02660000,0x02680000,4):
    w=img32(a)
    if w is None: continue
    # ldr r0,[pc,#imm] : cond 010 P U B W L Rn=15 Rd=0
    if (w & 0x0F7F0000)==0x051F0000 and ((w>>12)&0xF)==0:
        d=w & 0xFFF
        if (w>>23)&1: lit=a+8+d
        else: lit=a+8-d
        v=img32(lit)
        if v is not None and 0x40000000<=v<0x42000000:
            w2=img32(a+8)
            if w2 is not None and (w2 & 0xFFFF0FFF)==0xE5900000:
                print("   getter?0x%08X lit->global 0x%08X"%(a,v))
                seen+=1
                if seen>14: break
print("")
