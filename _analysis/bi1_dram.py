
"""唤醒 + 供握手位后，统计显示任务写到的 RAM 页，找可能的帧缓冲。"""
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
# 打开写页跟踪
c.dirty_pages=set()
c.enable_tracking()
pix=collections.Counter()
def onw(uc,access,address,size,value,user):
    if 0x40000000<=address<0x44000000:
        pix[(address>>12)]+=1
hw=uc.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw)
c.timer_enable=True; c._stop_reason=""
st=c.run(entry=pc0, max_ins=c.ins+20_000_000)
print("唤醒=%s 跑完 stop=%s ticks=%d"%(o["ok"],st["stop_reason"],st["timer_ticks"]))
print("DRAM 被写的 4K 页: %d"%len(pix))
print("")
print("=== 写次数最多的 25 个 DRAM 页 ===")
for pg,n in pix.most_common(25):
    print("   page 0x%08X  x%d"%(pg<<12,n))
# 把连续页聚成区块
pages=sorted(pix)
runs=[]; s0=pages[0]; prev=pages[0]
for p in pages[1:]:
    if p==prev+1: prev=p; continue
    runs.append((s0,prev)); s0=p; prev=p
runs.append((s0,prev))
print("")
print("=== 连续区块（>=4 页）===")
for a,b in runs:
    if b-a+1>=4:
        tot=sum(pix[p] for p in range(a,b+1))
        print("   0x%08X - 0x%08X  %d 页 (%d KB)  写 %d 次"%(a<<12,(b+1)<<12,b-a+1,(b-a+1)*4,tot))
