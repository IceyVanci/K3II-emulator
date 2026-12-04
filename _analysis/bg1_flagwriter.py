import sys
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
img=open("_analysis/p0_image.bin","rb").read()
TGT=0x40BBDAAC
c=Cpu(img,mode="strict",with_devices=True); c.timer_enable=True
hits=[]
def onw(uc,acc,addr,size,val,user):
    if len(hits)<40: hits.append((c.ins, uc.reg_read(UC_ARM_REG_PC), val, size))
c.mu.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw,begin=TGT,end=TGT+4)
c.run(max_ins=1_140_000_000)
print("writes to 0x%08X during full boot: %d" % (TGT,len(hits)))
for ins,pc,val,size in hits:
    print("   ins=%-12d pc=0x%08X val=%s size=%d" % (ins,pc,(hex(val) if val is not None else "?"),size))
c2,_=S.restore(img, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c2.mu
print("")
print("object 0x40BBDA68 dump:")
for k in range(0,0x60,16):
    b=bytes(uc.mem_read(0x40BBDA68+k,16))
    print("   +0x%02X: %s" % (k," ".join("%08X"%int.from_bytes(b[j:j+4],'little') for j in range(0,16,4))))
print("value at +0x44 = 0x%02X" % uc.mem_read(0x40BBDAAC,1)[0])
