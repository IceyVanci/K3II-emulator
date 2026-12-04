
"""唤醒槽 68（LV 任务，main=0x026743B0），看它是否在真实任务上下文里跑起 LV。"""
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
SP=u32(TB+0xE0)
print("槽68 TCB=0x%08X  saved SP=0x%08X  状态=%s"%(TB,SP,u8(TB+0x3B)))
print("保存帧：")
for k in range(0,24):
    v=u32(SP+k*4)
    tag=""
    if v and 0x02000000<=v<0x02A00000: tag="  (代码)"
    if k*4 in (0x54,): tag+="  <-- 恢复时的 PC"
    print("   [SP+0x%02X] = 0x%08X%s"%(k*4,v or 0,tag))
print("")
# 唤醒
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
print("唤醒=%s 槽68状态=%s"%(o["ok"],u8(TB+0x3B)))
# 自由跑，看 LV 是否启动
T={0x02673390:"LV 初始化入口",0x026743B0:"槽68 main",0x02662C04:"LVS 绑定",
   0x02672CE0:"LVS 构造",0x024F4D14:"层上传",0x02672E1C:"构造内 0x9744 处"}
H={x:0 for x in T}
pend={}; res=collections.Counter()
def p1(uc,address,size,user):
    if address in H: H[address]+=1
    if address==0x02544CB8: pend["r1"]=uc.reg_read(UC_ARM_REG_R1)
    elif address==0x02544CBC:
        v=pend.pop("r1",None)
        if v is not None: res[(v>>16 & 0xFFFF,uc.reg_read(UC_ARM_REG_R0))]+=1
h2=uc.hook_add(unicorn.UC_HOOK_CODE,p1)
c.timer_enable=True; c._stop_reason=""
st=c.run(entry=pc0, max_ins=c.ins+30_000_000)
uc.hook_del(h2)
print("跑完 stop=%s ticks=%d"%(st["stop_reason"],st["timer_ticks"]))
for a in sorted(T,key=lambda x:T[x]):
    print("   %-20s 0x%08X  %d"%(T[a],a,H[a]))
print("槽68 状态=%s"%u8(TB+0x3B))
print("")
print("内核服务画像：")
for (cl,r0),n in res.most_common(8):
    print("   服务类 0x%04X 返回 0x%08X x%d"%(cl,r0,n))
