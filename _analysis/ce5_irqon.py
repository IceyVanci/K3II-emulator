
"""关键假设：0x804D 的门是"调用时中断必须是开着的"（tst r4,#0xC0，r4=保存的CPSR）。
所以这次以 I=0/F=0 的 CPSR 调用 LV 链。"""
import sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3,
                               UC_ARM_REG_LR,UC_ARM_REG_PC,UC_ARM_REG_SP,UC_ARM_REG_CPSR)
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
LVS=0x41800000
def run(irq_on):
    c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
    uc=c.mu
    STUB=0x0F000FF0; STK=0x0F000F00
    try: uc.mem_read(0x0F000000,4)
    except Exception: uc.mem_map(0x0F000000,0x1000)
    uc.mem_write(STUB, b"\xFE\xFF\xFF\xEA")
    uc.mem_write(LVS, b"\x00"*0x10000)
    cpsr=uc.reg_read(UC_ARM_REG_CPSR)
    cpsr_use = (cpsr & ~0xC0) if irq_on else (cpsr | 0x80)
    def call(entry,args=(),limit=2000000):
        o={"ok":False}
        def p0(uc,address,size,user):
            if address==STUB: o["ok"]=True; unicorn.Uc.emu_stop(uc)
        h=uc.hook_add(unicorn.UC_HOOK_CODE,p0)
        c._pending_irq=None; c._irq_due=False; c._due_irq=None; c._wfi_resume=None
        c.timer_enable=False; c.irq_period=0
        uc.reg_write(UC_ARM_REG_CPSR,cpsr_use)
        uc.reg_write(UC_ARM_REG_LR,STUB); uc.reg_write(UC_ARM_REG_SP,STK)
        for i,a in enumerate(args): uc.reg_write([UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3][i],a)
        c.max_ins=c.ins+limit; c._stop_reason=""
        st=c.run(entry=entry, max_ins=c.max_ins)
        uc.hook_del(h)
        return o["ok"], st["stop_reason"]
    r1=call(0x02662C04,[LVS],limit=500000)
    r2=call(0x02672CE0,[LVS,0],limit=3000000)
    uc.mem_write(LVS+0x97A3, b"\x00")
    pend={}; res=collections.Counter()
    def p(uc,address,size,user):
        if address==0x02544CB8: pend["r1"]=uc.reg_read(UC_ARM_REG_R1)
        elif address==0x02544CBC:
            v=pend.pop("r1",None)
            if v is not None: res[(v>>16 & 0xFFFF, uc.reg_read(UC_ARM_REG_R0))]+=1
    W=collections.Counter()
    def onw(uc,access,address,size,value,user):
        if 0x20000000<=address<0x30000000: W[address]+=1
    h=uc.hook_add(unicorn.UC_HOOK_CODE,p); uc.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw)
    r3=call(0x02673390,[LVS],limit=10_000_000)
    uc.hook_del(h)
    dpu=sum(n for a,n in W.items() if 0x20800000<=a<0x20830000)
    return r1,r2,r3,res,dpu,sum(W.values())
for irq_on in (False,True):
    r1,r2,r3,res,dpu,tot=run(irq_on)
    print("=== 中断%s 调用 ==="%("开启" if irq_on else "关闭"))
    print("   绑定 %s | 构造 %s | LV %s | 设备写 %d | 显示控制器写 %d"%(r1,r2,r3,tot,dpu))
    for (cl,r0),n in res.most_common(6):
        print("     服务类 0x%04X 返回 0x%08X x%d"%(cl,r0,n))
