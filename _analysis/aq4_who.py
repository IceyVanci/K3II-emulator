import sys, collections
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
img=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(img, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
TGT=0xD0002054
info=collections.Counter(); samples=[]
def u32(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
    except Exception: return None
def onr(ucx,access,address,size,value,user):
    lr=ucx.reg_read(UC_ARM_REG_LR); r0=ucx.reg_read(UC_ARM_REG_R0)
    mask=u32(r0+0x24) if r0 else None
    info[(lr,mask)]+=1
    if len(samples)<8: samples.append((c.ins,lr,r0,mask))
c.mu.hook_add(unicorn.UC_HOOK_MEM_READ,onr,begin=TGT,end=TGT+4)
c.resume(c.ins+50_000_000)
print("reads of gpio+0x54: %d" % sum(info.values()))
for (lr,mask),n in info.most_common(12):
    print("   x%-5d caller=0x%08X mask=0x%08X" % (n,lr,mask or 0))
print("samples:")
for ins,lr,r0,mask in samples: print("   ins=%d caller=0x%08X obj=0x%08X mask=0x%X" % (ins,lr,r0,mask or 0))
