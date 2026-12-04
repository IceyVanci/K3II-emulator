
"""唤醒槽 68 后：抓控制台输出 + 它现在等什么。"""
import sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_LR,UC_ARM_REG_PC,UC_ARM_REG_SP,UC_ARM_REG_CPSR)
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
def u32(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
    except Exception: return None
def u8(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,1)),"little")
    except Exception: return None
TB=0x409F8008+68*0xF0
STUB=0x0F000FF0; STK=0x0F0007F0
try: uc.mem_read(0x0F000000,4)
except Exception: uc.mem_map(0x0F000000,0x1000)
uc.mem_write(STUB, b"\xFE\xFF\xFF\xEA")
pc0=uc.reg_read(UC_ARM_REG_PC); cpsr0=uc.reg_read(UC_ARM_REG_CPSR)
c._pending_irq=None; c._irq_due=False; c._due_irq=None; c._wfi_resume=None
c.timer_enable=False; c.irq_period=0
uc.reg_write(UC_ARM_REG_CPSR,cpsr0|0x80)
uc.reg_write(UC_ARM_REG_LR,STUB); uc.reg_write(UC_ARM_REG_SP,STK)
uc.reg_write(UC_ARM_REG_R0,TB); uc.reg_write(UC_ARM_REG_R1,0)
o={"ok":False}
def p0(uc,address,size,user):
    if address==STUB: o["ok"]=True; unicorn.Uc.emu_stop(uc)
h=uc.hook_add(unicorn.UC_HOOK_CODE,p0)
c.max_ins=c.ins+300_000; c._stop_reason=""
c.run(entry=0x0213F068, max_ins=c.max_ins)
uc.hook_del(h)
uc.reg_write(UC_ARM_REG_SP,0x409F7FF8); uc.reg_write(UC_ARM_REG_CPSR,cpsr0)
print("唤醒=%s"%o["ok"])
buf=bytearray()
def onw(uc,access,address,size,value,user):
    if address in (0x30080054,0x3008005D) and len(buf)<3000:
        buf.append(value & 0xFF)
uc.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw)
c.timer_enable=True; c._stop_reason=""
st=c.run(entry=pc0, max_ins=c.ins+10_000_000)
print("跑完 stop=%s ticks=%d"%(st["stop_reason"],st["timer_ticks"]))
print("")
txt=bytes(buf).decode("ascii","replace")
lines=[l for l in txt.split("\n") if l.strip()]
print("控制台输出 %d 行，去重后："%len(lines))
seen=collections.Counter(lines)
for l,n in seen.most_common(15):
    print("   [%dx] %s"%(n,l[:120]))
print("")
print("槽68 状态=%s  TCB+0x4C(等待对象)=0x%08X  TCB+0x00=0x%08X TCB+0x04=0x%08X"%(
    u8(TB+0x3B), u32(TB+0x4C) or 0, u32(TB) or 0, u32(TB+4) or 0))
print("cur=0x%08X ready=0x%08X"%(u32(0x409F6820) or 0, u32(0x409F6824) or 0))
