
"""给 0xD0002054 的 bit1 供上「硬件已就绪」，看显示任务是否继续往下走。"""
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
# 给硬件状态位供上值
uc.mem_write(0xD0002054, (2).to_bytes(4,"little"))
print("注入后 0xD0002054 读出 = 0x%08X"%(rd(0xD0002054) or 0))
W=collections.defaultdict(collections.Counter); P=collections.defaultdict(set)
def onw(uc,access,address,size,value,user):
    if isdev(address):
        W[address][value]+=1; P[address].add(uc.reg_read(UC_ARM_REG_PC))
hw=uc.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw)
k={0x02714E1C:"slot66 main",0x02714F54:"start-work",0x02714F18:"arm",0x02703BF0:"poll isSet"}
hh={x:0 for x in k}
def p2(uc,address,size,user):
    if address in hh: hh[address]+=1
hp=uc.hook_add(unicorn.UC_HOOK_CODE,p2)
c.timer_enable=True; c._stop_reason=""
st=c.run(entry=pc0, max_ins=c.ins+20_000_000)
print("跑完 stop=%s ticks=%d"%(st["stop_reason"],st["timer_ticks"]))
for a in sorted(k,key=lambda x:k[x]): print("   %-14s 0x%08X  %d"%(k[a],a,hh[a]))
print("")
print("=== 注入后的设备写（前 25）===")
for a in sorted(W,key=lambda x:-sum(W[x].values()))[:25]:
    tot=sum(W[a].values())
    vals=" ".join("0x%X×%d"%(v,n) for v,n in W[a].most_common(3))
    print("   0x%08X x%-5d %-30s pc=%s"%(a,tot,vals,", ".join("0x%08X"%p for p in list(P[a])[:3])))
print("")
print("0xD0002054 现在 = 0x%08X"%(rd(0xD0002054) or 0))
