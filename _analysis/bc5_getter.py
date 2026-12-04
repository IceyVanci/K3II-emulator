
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
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
print("=== getter 0x026662BC ===")
for i in md.disasm(bytes(IMG[0x026662BC-BASE:0x026662BC-BASE+0x70]),0x026662BC):
    print("   0x%08X  %-8s %s"%(i.address,i.mnemonic,i.op_str))
print("")
print("global 0x4040B980 = 0x%08X"%u32(0x4040B980))
for off in range(0,0x40,4):
    print("   [0x4040B980+0x%02X] = 0x%08X"%(off,u32(0x4040B980+off) or 0))
