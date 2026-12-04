
"""唤醒 + 供 bit1 之后：找出显示任务的下一个握手点，以及它写了哪些设备。"""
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
def isdev(a):
    return ((0x20000000<=a<0x21000000) or (0x30000000<=a<0x31000000) or
            (0xC0000000<=a<0xE0000000) or (0xF8000000<=a<0xFFFF0000) or
            (0xCF000000<=a<0xCF010000))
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
R=collections.Counter(); RP=collections.defaultdict(set)
W=collections.defaultdict(collections.Counter); WP=collections.defaultdict(set)
def onr(uc,access,address,size,value,user):
    if isdev(address):
        R[address]+=1; RP[address].add(uc.reg_read(UC_ARM_REG_PC))
def onw(uc,access,address,size,value,user):
    if isdev(address):
        W[address][value]+=1; WP[address].add(uc.reg_read(UC_ARM_REG_PC))
hr=uc.hook_add(unicorn.UC_HOOK_MEM_READ,onr)
hw=uc.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw)
c.timer_enable=True; c._stop_reason=""
st=c.run(entry=pc0, max_ins=c.ins+20_000_000)
print("跑完 stop=%s ticks=%d"%(st["stop_reason"],st["timer_ticks"]))
print("")
print("=== 被读最多的设备寄存器（轮询候选，前 12）===")
for a,n in R.most_common(12):
    print("   0x%08X  x%-6d pcs=%s"%(a,n,", ".join("0x%08X"%p for p in list(RP[a])[:3])))
print("")
print("=== 被写最多的设备寄存器（前 15）===")
for a,n in W.most_common(15):
    print("   0x%08X  x%-6d 值=%s pcs=%s"%(a,sum(W[a].values()),
        " ".join("0x%X×%d"%(v,c2) for v,c2 in W[a].most_common(3)),
        ", ".join("0x%08X"%p for p in list(WP[a])[:2])))
print("")
print("0xD0002054 现在 = 0x%08X"%(rd(0xD0002054) or 0))
