import sys
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
img=open("_analysis/p0_image.bin","rb").read()
LVS=0x40BBDCB8
A=LVS+0xAC8C; B=LVS+0xACAD; C=LVS+0xD258
c,_=S.restore(img, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
def u8(a): return uc.mem_read(a,1)[0]
def u32(a): return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
print("LVS object = 0x%08X" % LVS)
print("flag A [0x%08X] = 0x%08X" % (A,u32(A)))
print("flag B [0x%08X] = 0x%02X" % (B,u8(B)))
print("flag C [0x%08X] = 0x%02X" % (C,u8(C)))
print("display obj [LVS+0x9758] = 0x%08X" % u32(LVS+0x9758))
