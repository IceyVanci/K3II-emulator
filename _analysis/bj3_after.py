
"""在显示任务第一次「按门铃」后，抓它紧接着访问的所有设备 —— 这就是握手协议。"""
import sys
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_LR,UC_ARM_REG_PC,UC_ARM_REG_SP,UC_ARM_REG_CPSR)
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
TCB66=0x409F8008+66*0xF0; DISP=0x40BBDA60
STUB=0x0F000FF0; STK=0x0F0007F0
try: uc.mem_read(0x0F000000,4)
except Exception: uc.mem_map(0x0F000000,0x1000)
uc.mem_write(STUB, b"\xFE\xFF\xFF\xEA")
uc.mem_write(DISP+0x44, b"\x01")
pc0=uc.reg_read(UC_ARM_REG_PC); cpsr0=uc.reg_read(UC_ARM_REG_CPSR)
c._pending_irq=None; c._irq_due=False; c._due_irq=None; c._wfi_resume=None
c.timer_enable=False; c.irq_period=0
uc.reg_write(UC_ARM_REG_CPSR, cpsr0|0x80)
uc.reg_write(UC_ARM_REG_LR, STUB); uc.reg_write(UC_ARM_REG_SP, STK)
uc.reg_write(UC_ARM_REG_R0, TCB66); uc.reg_write(UC_ARM_REG_R1, 0)
o={"ok":False}
def p0(uc,address,size,user):
    if address==STUB: o["ok"]=True; unicorn.Uc.emu_stop(uc)
h=uc.hook_add(unicorn.UC_HOOK_CODE,p0)
c.max_ins=c.ins+300_000; c._stop_reason=""
c.run(entry=0x0213F068, max_ins=c.max_ins)
uc.hook_del(h)
uc.reg_write(UC_ARM_REG_SP,0x409F7FF8); uc.reg_write(UC_ARM_REG_CPSR,cpsr0)
uc.mem_write(0xD0002054, (2).to_bytes(4,"little"))
state={"armed":False,"log":[]}
def isdev(a):
    return ((0x20000000<=a<0x21000000) or (0x30000000<=a<0x31000000) or
            (0xC0000000<=a<0xE0000000) or (0xF8000000<=a<0xFFFF0000) or
            (0xCF000000<=a<0xCF010000))
def p1(uc,address,size,user):
    if address==0x024F409C and not state["armed"]:
        state["armed"]=True
        state["log"].append(("KCALL","doorbell",0,0,address))
    if len(state["log"])>=60: unicorn.Uc.emu_stop(uc)
def onw(uc,access,address,size,value,user):
    if state["armed"] and isdev(address):
        state["log"].append(("W",address,size,value,uc.reg_read(UC_ARM_REG_PC)))
def onr(uc,access,address,size,value,user):
    if state["armed"] and isdev(address):
        state["log"].append(("R",address,size,None,uc.reg_read(UC_ARM_REG_PC)))
hp=uc.hook_add(unicorn.UC_HOOK_CODE,p1)
hw=uc.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw)
hr=uc.hook_add(unicorn.UC_HOOK_MEM_READ,onr)
c.timer_enable=True; c._stop_reason=""
st=c.run(entry=pc0, max_ins=c.ins+20_000_000)
print("唤醒=%s stop=%s ticks=%d armed=%s log=%d"%(o["ok"],st["stop_reason"],st["timer_ticks"],state["armed"],len(state["log"])))
print("")
print("=== 门铃之后的设备访问序列 ===")
for k,a,s2,v,pcv in state["log"]:
    if k=="KCALL": print("   --- 门铃 0x024F409C ---")
    else: print("   %s 0x%08X size=%d val=%-10s pc=0x%08X"%(k,a,s2,("0x%X"%v) if v is not None else "-",pcv))
