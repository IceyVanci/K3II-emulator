
"""rev41：唤醒槽 66（呈现任务），观察显示控制器。简化干净版。"""
import sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_LR,UC_ARM_REG_SP,UC_ARM_REG_CPSR
from unicorn.arm_const import UC_ARM_REG_R0,UC_ARM_REG_R1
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

TB0=0x409F8008; T66=TB0+66*0xF0
print("槽66 TCB=0x%08X 状态=%s main=0x%08X 等待对象=0x%08X 句柄=0x%08X"%(
    T66,u8(T66+0x3B),
    u32((u32(u32(T66+0x0C) or 0) or 0)+8) or 0,
    u32(T66+0x4C) or 0, u32(0x40A02528+8) or 0), flush=True)

W={"present循环":0x02714DB0,"图层提交":0x02714D8C,"描述符":0x024B70D4,"编程DPU":0x024F3C20,
   "present构造":0x02714BDC,"present初始化":0x02714B24,"显示入口":0x026C2550}
H=collections.Counter(); D=collections.Counter(); LAY=collections.Counter()
WP=collections.Counter()
def onw(uc,access,address,size,value,user):
    if 0x20800000<=address<0x20830000:
        D[(address,value)]+=1
        try: WP[(uc.reg_read(UC_ARM_REG_PC),address,value)]+=1
        except Exception: pass
    if 0x404A7900<=address<0x404A7980: LAY[(address,value)]+=1
def oncode(uc,address,size,user):
    n=W.get(address)
    if n is not None: H[n]+=1
uc.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw)
uc.hook_add(unicorn.UC_HOOK_CODE,oncode)

STUB=0x0F000FF0; STK=0x0F0007F0
try: uc.mem_read(0x0F000000,4)
except Exception: uc.mem_map(0x0F000000,0x1000)
uc.mem_write(STUB,b"\xFE\xFF\xFF\xEA")
pc0=uc.reg_read(UC_ARM_REG_PC); cpsr0=uc.reg_read(UC_ARM_REG_CPSR)
done={"ok":False}
def p0(uc,a,s,user):
    if a==STUB: done["ok"]=True; unicorn.Uc.emu_stop(uc)
h=uc.hook_add(unicorn.UC_HOOK_CODE,p0)
c._pending_irq=None; c._irq_due=False; c._due_irq=None; c._wfi_resume=None
c.timer_enable=False; c.irq_period=0
uc.reg_write(UC_ARM_REG_CPSR,cpsr0|0x80); uc.reg_write(UC_ARM_REG_LR,STUB); uc.reg_write(UC_ARM_REG_SP,STK)
uc.reg_write(UC_ARM_REG_R0,T66); uc.reg_write(UC_ARM_REG_R1,0)
c.max_ins=c.ins+300_000; c._stop_reason=""
c.run(entry=0x0213F068,max_ins=c.max_ins)
uc.hook_del(h)
uc.reg_write(UC_ARM_REG_CPSR,cpsr0); uc.reg_write(UC_ARM_REG_SP,0x409F7FF8)
print("make-ready %s；槽66 状态=%s"%(("成功" if done["ok"] else "失败"), u8(T66+0x3B)), flush=True)

c.timer_enable=True; c._stop_reason=""
try:
    st=c.run(entry=pc0,max_ins=c.ins+30_000_000)
    stop=st["stop_reason"]
except Exception as e:
    stop="uc-error:"+repr(e)[:120]
print("跑完 stop=%s 槽66状态=%s 命中=%s"%(stop,u8(T66+0x3B),dict(H)), flush=True)
print("显示控制器写=%d  层表写=%d"%(sum(D.values()),sum(LAY.values())), flush=True)
print("=== 显示写点（pc, 地址, 值）前 15 ===")
for (pc,a,v),n in WP.most_common(15): print("   pc=0x%08X write 0x%08X <- 0x%08X x%d"%(pc,a,v,n))
for (a,v),n in sorted(LAY.items())[:15]: print("   层表 0x%08X <- 0x%08X x%d"%(a,v,n))