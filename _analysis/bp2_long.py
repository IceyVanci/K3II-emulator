
"""唤醒后跑得更久（2 亿条），看显示任务是否会自行走出握手循环、进入绘制/上传。"""
import sys, collections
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
def rd(a,n=4):
    try: return int.from_bytes(bytes(uc.mem_read(a,n)),"little")
    except Exception: return None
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
T={0x024F4D40:"upload entry",0x024F4D50:"A store",0x024F4D98:"0x20814000 store",
   0x024F409C:"doorbell",0x02714F54:"start-work",0x02714F18:"arm",
   0x024E1070:"hot accessor1",0x024E11C8:"hot accessor2"}
hh={x:0 for x in T}
ui=collections.Counter()
def p1(uc,address,size,user):
    if address in hh: hh[address]+=1
    if 0x02430000<=address<0x02480000: ui[address]+=1
hp=uc.hook_add(unicorn.UC_HOOK_CODE,p1)
c.timer_enable=True; c._stop_reason=""
st=c.run(entry=pc0, max_ins=c.ins+200_000_000)
print("唤醒=%s stop=%s ins=%d ticks=%d"%(o["ok"],st["stop_reason"],st["instructions"],st["timer_ticks"]))
for a in sorted(T,key=lambda x:T[x]): print("   %-20s 0x%08X  %d"%(T[a],a,hh[a]))
print("")
print("服务界面区 0x02430000-0x02480000 命中: %d（不同地址 %d）"%(sum(ui.values()),len(ui)))
print("槽66 state=%s  cur=0x%08X"%(rd(TCB66+0x3B,1),rd(0x409F6820) or 0))
print("0x20810000 前 8 字：%s"%(" ".join("0x%08X"%(rd(0x20810000+k*4) or 0) for k in range(8))))
