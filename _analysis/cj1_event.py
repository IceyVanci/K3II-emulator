
"""事件对象 0x40A02588 在稳态里有被写吗（=有人发事件吗）？"""
import sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_LR, UC_ARM_REG_R0
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
def u32(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
    except Exception: return None
EV=0x40A02588
print("事件对象 0x%08X 当前内容："%EV)
for k in range(8):
    print("   [+0x%02X] = 0x%08X"%(k*4,u32(EV+k*4) or 0))
W=collections.Counter()
def onw(uc,access,address,size,value,user):
    if EV<=address<EV+0x20:
        W[(address,size,value,uc.reg_read(UC_ARM_REG_PC),uc.reg_read(UC_ARM_REG_LR))]+=1
uc.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw)
c.timer_enable=True; c._stop_reason=""
st=c.run(max_ins=c.ins+20_000_000)
print("")
print("稳态 20M 内对该事件对象的写：%d 次（stop=%s）"%(sum(W.values()),st["stop_reason"]))
for (a,s,v,pcv,lr),n in W.most_common(10):
    print("   0x%08X size=%d val=0x%08X pc=0x%08X lr=0x%08X x%d"%(a,s,v,pcv,lr,n))
