
import sys
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_PC, UC_ARM_REG_R4
from k3ii.engine.cpu import Cpu
IMG=open("_analysis/p0_image.bin","rb").read()
c=Cpu(IMG, mode="strict", with_devices=True)
c.timer_enable=True
uc=c.mu
cap={}
def probe(uc,address,size,user):
    if address==0x02672CE0 and "lvs" not in cap:
        cap["lvs"]=uc.reg_read(UC_ARM_REG_R0)
        cap["ins"]=c.ins
        uc.emu_stop()
c.mu.hook_add(unicorn.UC_HOOK_CODE, probe)
st=c.run(max_ins=1_200_000_000)
print("stop=%s ins=%d"%(st["stop_reason"],st["instructions"]))
print("LVS object pointer (r0 at 0x02672CE0) = 0x%08X  (ins=%d)"%(cap.get("lvs",0),cap.get("ins",-1)))
