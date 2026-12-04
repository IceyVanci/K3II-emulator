
"""rev40：唤醒槽 66（呈现任务），看显示控制器是否被编程。"""
import sys, collections, hashlib
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_LR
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
def w32(a,v): uc.mem_write(a,(v&0xFFFFFFFF).to_bytes(4,"little"))

TB0=0x409F8008
T66=TB0+66*0xF0
print("槽66 TCB=0x%08X 状态=%s arg=0x%08X vt=0x%08X main=0x%08X 等待对象=0x%08X"%(
    T66,u8(T66+0x3B),u32(T66+0x0C) or 0, u32(u32(T66+0x0C) or 0) or 0,
    u32((u32(u32(T66+0x0C) or 0) or 0)+8) or 0, u32(T66+0x4C) or 0))
print("等待对象 0x40A02528: 句柄=0x%08X 属性=0x%08X 位图=0x%08X"%(
    u32(0x40A02528+8) or 0, u32(0x40A02528+0x10) or 0, u32(0x40A02528+0x1C) or 0))
print("")

W={"present循环":0x02714DB0,"图层提交":0x02714D8C,"描述符":0x024B70D4,"编程DPU":0x024F3C20,
   "present构造":0x02714BDC,"present初始化":0x02714B24,"显示入口":0x026C2550}
H=collections.Counter(); D=collections.Counter(); LAY=collections.Counter()
def onw(uc,access,address,size,value,user):
    if 0x20800000<=address<0x20830000: D[(address,value)]+=1
    if 0x404A7900<=address<0x404A7980: LAY[(address,value)]+=1
def oncode(uc,address,size,user):
    for k,v in W.items():
        if address==v: H[k]+=1
uc.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw)
uc.hook_add(unicorn.UC_HOOK_CODE,oncode)

# 用内核原语 make-ready 槽 66
STUB=0x0F000FF0; STK=0x0F0007F0
for base,size in ((0x0F000000,0x1000),):
    try: uc.mem_read(base,4)
    except Exception: uc.mem_map(base,size)
uc.mem_write(STUB,b"\xFE\xFF\xFF\xEA")
pc0=uc.reg_read(UC_ARM_REG_PC); cpsr_save=uc.reg_read(0x20000000) if False else None
from unicorn.arm_const import UC_ARM_REG_CPSR
cpsr0=uc.reg_read(UC_ARM_REG_CPSR)
done={"ok":False}
def p0(uc,a,s,user):
    if a==STUB: done["ok"]=True; unicorn.Uc.emu_stop(uc)
h=uc.hook_add(unicorn.UC_HOOK_CODE,p0)
c._pending_irq=None; c._irq_due=False; c._due_irq=None; c._wfi_resume=None
c.timer_enable=False; c.irq_period=0
uc.reg_write(UC_ARM_REG_CPSR,cpsr0|0x80); uc.reg_write(UC_ARM_REG_LR,STUB); uc.reg_write(UC_ARM_REG_SP,STK)
uc.reg_write(0x20000000 if False else 0x20000000,0) if False else None
from unicorn.arm_const import UC_ARM_REG_R0 as R0, UC_ARM_REG_R1 as R1
uc.reg_write(R0,T66); uc.reg_write(R1,0)
c.max_ins=c.ins+300_000; c._stop_reason=""
c.run(entry=0x0213F068,max_ins=c.max_ins)
uc.hook_del(h)
uc.reg_write(UC_ARM_REG_CPSR,cpsr0); uc.reg_write(UC_ARM_REG_SP,0x409F7FF8)
print("make-ready 调用 %s；槽66 状态=%s"%("成功" if done["ok"] else "失败", u8(T66+0x3B)))

c.timer_enable=True; c._stop_reason=""
st=None
try:
    st=c.run(entry=pc0,max_ins=c.ins+40_000_000)
    stop=st["stop_reason"]
except Exception as e:
    stop="uc-error:"+repr(e)[:100]
print("跑完 stop=%s 槽66状态=%s 命中=%s"%(stop,u8(T66+0x3B),dict(H)))
print("显示控制器写=%d  层表写=%d"%(sum(D.values()),sum(LAY.values())))
for (a,v),n in sorted(D.items())[:15]: print("   显示 0x%08X <- 0x%08X x%d"%(a,v,n))
for (a,v),n in sorted(LAY.items())[:15]: print("   层表 0x%08X <- 0x%08X x%d"%(a,v,n))
