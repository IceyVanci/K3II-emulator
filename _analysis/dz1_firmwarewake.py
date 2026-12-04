
"""用固件自己的唤醒 API（0x0213EBA4(任务号, 掩码位)）反复唤醒槽 68，让 LV 正常推进。"""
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
uc.mem_write(LVS, b"\x00"*0x10000)
pc0=uc.reg_read(UC_ARM_REG_PC); cpsr0=uc.reg_read(UC_ARM_REG_CPSR)
def call(entry,args=(),limit=2_000_000):
    o={"ok":False}
    def p0(uc,address,size,user):
        if address==STUB: o["ok"]=True; unicorn.Uc.emu_stop(uc)
    h=uc.hook_add(unicorn.UC_HOOK_CODE,p0)
    c._pending_irq=None; c._irq_due=False; c._due_irq=None; c._wfi_resume=None
    c.timer_enable=False; c.irq_period=0
    uc.reg_write(UC_ARM_REG_CPSR,cpsr0|0x80)
    uc.reg_write(UC_ARM_REG_LR,STUB); uc.reg_write(UC_ARM_REG_SP,STK)
    for i,a in enumerate(args):
        uc.reg_write([UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3][i],a)
    c.max_ins=c.ins+limit; c._stop_reason=""
    st=c.run(entry=entry, max_ins=c.max_ins)
    uc.hook_del(h)
    uc.reg_write(UC_ARM_REG_SP,0x409F7FF8); uc.reg_write(UC_ARM_REG_CPSR,cpsr0)
    return o["ok"]
call(0x02662C04,[LVS],500_000)
SP=u32(TB+0xE0)
uc.mem_write(SP, ((LVS+0x14)&0xFFFFFFFF).to_bytes(4,"little"))
uc.mem_write(SP+0x54, (0x026743B0).to_bytes(4,"little"))
call(0x0213F068,[TB,0],300_000)
K={0x02673390:"LV_init",0x02672CE0:"ctor",0x024F4D14:"upload"}
H=collections.Counter(); D=collections.Counter(); FB=collections.Counter()
def p(uc,address,size,user):
    if address in K: H[K[address]]+=1
def onw(uc,access,address,size,value,user):
    if 0x20800000<=address<0x20830000: D[(address,value)]+=1
    if 0x20A00000<=address<0x20D00000: FB[address>>12]+=1
hh=uc.hook_add(unicorn.UC_HOOK_CODE,p); uc.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw)
c.timer_enable=True; c._stop_reason=""
wakes=0
for r in range(40):
    try:
        c.run(entry=pc0, max_ins=c.ins+2_000_000)
    except Exception as e:
        print("异常:",type(e).__name__,e); break
    st=u8(TB+0x3B)
    if st==2:
        ok=call(0x0213EBA4,[69,1],200_000)
        wakes+=1
        if wakes<=3: print("   调用固件唤醒 API: 返回=%s"%(ok,))
uc.hook_del(hh)
print("")
print("唤醒调用次数=%d 关键点=%s"%(wakes,dict(H)))
print("显示控制器写=%d 帧缓冲写=%d"%(sum(D.values()),sum(FB.values())))
for (a,v),n in sorted(D.items())[:10]:
    print("   0x%08X <- 0x%08X x%d"%(a,v,n))
print("槽68 状态=%s"%u8(TB+0x3B))
