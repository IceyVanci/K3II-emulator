
"""精确列出唤醒后的显示任务访问的设备寄存器（不做 16 字节聚合）。"""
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
W=collections.defaultdict(collections.Counter); R=collections.Counter()
P=collections.defaultdict(collections.Counter)
def onw(uc,access,address,size,value,user):
    if isdev(address):
        W[address][value]+=1
        P[address][uc.reg_read(UC_ARM_REG_PC)]+=1
def onr(uc,access,address,size,value,user):
    if isdev(address): R[address]+=1
hw=uc.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw)
hr=uc.hook_add(unicorn.UC_HOOK_MEM_READ,onr)
c.timer_enable=True; c._stop_reason=""
st=c.run(entry=pc0, max_ins=c.ins+20_000_000)
print("唤醒=%s stop=%s ticks=%d"%(o["ok"],st["stop_reason"],st["timer_ticks"]))
print("")
print("=== 精确写地址（前 25）===")
for a in sorted(W, key=lambda x:-sum(W[x].values()))[:25]:
    tot=sum(W[a].values())
    vals=" ".join("0x%X×%d"%(v,n) for v,n in W[a].most_common(4))
    pcs=", ".join("0x%08X"%p for p in list(P[a])[:3])
    print("   0x%08X  x%-5d 值: %-34s pc: %s"%(a,tot,vals,pcs))
print("")
print("=== 精确读地址（前 15）===")
for a,n in R.most_common(15):
    print("   0x%08X  x%d"%(a,n))
