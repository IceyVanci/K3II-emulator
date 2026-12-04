
import sys
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
img=open("_analysis/p0_image.bin","rb").read()
BASE=0x409F8008; STRIDE=0xF0
IDLE=0x02151A30; STK=0x0F001000
def u32(uc,a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
    except Exception: return None
c,_=S.restore(img, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
uc.mem_map(0x0F000000,0x2000)
a=BASE+2*STRIDE
d=u32(uc,a+0x40); mask=u32(uc,d)
saved={r:uc.reg_read(r) for r in (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_LR,UC_ARM_REG_SP,UC_ARM_REG_CPSR)}
uc.reg_write(UC_ARM_REG_R0,a); uc.reg_write(UC_ARM_REG_R1,mask)
uc.reg_write(UC_ARM_REG_LR,IDLE); uc.reg_write(UC_ARM_REG_SP,STK)
hit={"v":False}
def on(ucx,a_,s,u):
    if a_==IDLE and not hit["v"]: hit["v"]=True; ucx.emu_stop()
h=uc.hook_add(unicorn.UC_HOOK_CODE,on,begin=IDLE,end=IDLE)
c._probing=True
try: uc.emu_start(0x0213F068,0,0,200000)
finally:
    c._probing=False; uc.hook_del(h)
for r,v in saved.items(): uc.reg_write(r,v)
seen=[]
def onc(ucx,addr,s,u):
    if addr==0x0212AAB8 and len(seen)<4:
        seen.append((c.ins, ucx.reg_read(UC_ARM_REG_R4), ucx.reg_read(UC_ARM_REG_R5), ucx.reg_read(UC_ARM_REG_R6)))
h2=uc.hook_add(unicorn.UC_HOOK_CODE,onc,begin=0x0212AAB8,end=0x0212AAB8)
c.resume(c.ins+2_000_000)
uc.hook_del(h2)
print("命中 0x0212AAB8（读条件字处）%d 次" % len(seen))
for ins,r4,r5,r6 in seen:
    print("   ins=%-12d r4(对象)=0x%08X r5(mode)=0x%X r6(掩码)=0x%X" % (ins,r4,r5,r6))
    if 0x40000000<=r4<0xC0000000 and (r4&3)==0:
        vals=[u32(uc,r4+k) for k in (0,4,8,0xC,0x10,0x14,0x18,0x1C,0x20)]
        print("      对象内容: " + " ".join("0x%08X"%(v or 0) for v in vals))
