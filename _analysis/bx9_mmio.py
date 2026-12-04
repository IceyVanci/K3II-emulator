
"""LV 初始化跑起来后，它到底碰了哪些设备？（这是出画面的关键证据）"""
import sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3,
                               UC_ARM_REG_LR,UC_ARM_REG_PC,UC_ARM_REG_SP,UC_ARM_REG_CPSR)
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
LVS=0x41800000
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
try: uc.mem_map(0x00001000,0x3000)
except Exception: pass
STUB=0x0F000FF0; STK=0x0F000F00
try: uc.mem_read(0x0F000000,4)
except Exception: uc.mem_map(0x0F000000,0x1000)
uc.mem_write(STUB, b"\xFE\xFF\xFF\xEA")
uc.mem_write(LVS, b"\x00"*0x10000)
cpsr=uc.reg_read(UC_ARM_REG_CPSR)
def call(entry,args=(),limit=1000000):
    o={"ok":False}
    def p0(uc,address,size,user):
        if address==STUB: o["ok"]=True; unicorn.Uc.emu_stop(uc)
    h=uc.hook_add(unicorn.UC_HOOK_CODE,p0)
    c._pending_irq=None; c._irq_due=False; c._due_irq=None; c._wfi_resume=None
    c.timer_enable=False; c.irq_period=0
    uc.reg_write(UC_ARM_REG_CPSR,cpsr|0x80)
    uc.reg_write(UC_ARM_REG_LR,STUB); uc.reg_write(UC_ARM_REG_SP,STK)
    for i,a in enumerate(args): uc.reg_write([UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3][i],a)
    c.max_ins=c.ins+limit; c._stop_reason=""
    st=c.run(entry=entry, max_ins=c.max_ins)
    uc.hook_del(h)
    return o["ok"], st["stop_reason"]
call(0x02662C04,[LVS])
call(0x02672CE0,[LVS,0])
print("绑定与构造完成，开始 LV 初始化并抓 MMIO")
def isdev(a):
    return ((0x20000000<=a<0x30000000) or (0x30000000<=a<0x40000000) or
            (0xC0000000<=a<0xE0000000) or (0xF8000000<=a<0xFFFF0000))
W=collections.Counter(); R=collections.Counter(); P=collections.defaultdict(set)
def onw(uc,access,address,size,value,user):
    if isdev(address): W[address]+=1; P[address].add(uc.reg_read(UC_ARM_REG_PC))
def onr(uc,access,address,size,value,user):
    if isdev(address): R[address]+=1
uc.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw)
uc.hook_add(unicorn.UC_HOOK_MEM_READ,onr)
ok,st=call(0x02673390,[LVS],limit=20_000_000)
print("LV 初始化: 返回=%s stop=%s 执行 %d 条"%(ok,st,c.ins))
print("")
print("=== 设备写 top 20 ===")
for a,n in W.most_common(20):
    print("   0x%08X x%-6d pcs=%s"%(a,n,", ".join("0x%08X"%p for p in list(P[a])[:2])))
print("=== 设备读 top 15 ===")
for a,n in R.most_common(15): print("   0x%08X x%d"%(a,n))
print("")
print("显示控制器 0x20800000-0x20830000 访问: 写 %d 读 %d"%(
  sum(n for a,n in W.items() if 0x20800000<=a<0x20830000),
  sum(n for a,n in R.items() if 0x20800000<=a<0x20830000)))
print("帧缓冲 0x20A00000 访问: 写 %d"%(sum(n for a,n in W.items() if 0x20A00000<=a<0x20B00000)))
