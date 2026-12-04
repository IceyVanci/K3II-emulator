
"""用阻塞时记录的标志 0x3E8 唤醒槽 68，看它能否走出等待。"""
import sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3,
                               UC_ARM_REG_LR,UC_ARM_REG_PC,UC_ARM_REG_SP,UC_ARM_REG_CPSR)
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
def run(flags, rounds):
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
    def call(entry,args,limit=300000):
        o={"ok":False}
        def p0(uc,address,size,user):
            if address==STUB: o["ok"]=True; unicorn.Uc.emu_stop(uc)
        h=uc.hook_add(unicorn.UC_HOOK_CODE,p0)
        c._pending_irq=None; c._irq_due=False; c._due_irq=None; c._wfi_resume=None
        c.timer_enable=False; c.irq_period=0
        uc.reg_write(UC_ARM_REG_CPSR,cpsr0|0x80)
        uc.reg_write(UC_ARM_REG_LR,STUB); uc.reg_write(UC_ARM_REG_SP,STK)
        for i,a in enumerate(args): uc.reg_write([UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3][i],a)
        c.max_ins=c.ins+limit; c._stop_reason=""
        st=c.run(entry=entry, max_ins=c.max_ins)
        uc.hook_del(h)
        uc.reg_write(UC_ARM_REG_SP,0x409F7FF8); uc.reg_write(UC_ARM_REG_CPSR,cpsr0)
        return o["ok"], st["stop_reason"]
    H=collections.Counter()
    K={0x02673390:"LV_init",0x026743B0:"lv_main",0x02662C04:"bind",0x02672CE0:"ctor",
       0x024F4D14:"upload",0x0213F3D8:"block"}
    W=collections.Counter(); pend={}; res=collections.Counter()
    def p(uc,address,size,user):
        if address in K: H[K[address]]+=1
        if address==0x02544CB8: pend["r1"]=uc.reg_read(UC_ARM_REG_R1)
        elif address==0x02544CBC:
            v=pend.pop("r1",None)
            if v is not None: res[(v>>16 & 0xFFFF,uc.reg_read(UC_ARM_REG_R0))]+=1
    def onw(uc,access,address,size,value,user):
        if 0x20000000<=address<0x30000000: W[address]+=1
    h=uc.hook_add(unicorn.UC_HOOK_CODE,p); uc.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw)
    for r in range(rounds):
        call(0x0213F068,[TB,flags])
        c.timer_enable=True; c._stop_reason=""
        c.run(entry=pc0, max_ins=c.ins+3_000_000)
    uc.hook_del(h)
    dpu=sum(n for a,n in W.items() if 0x20800000<=a<0x20830000)
    return H,res,dpu,sum(W.values()),u8(TB+0x3B)
H,res,dpu,tot,state=run(0x3E8, 3)
print("=== 用标志 0x3E8 唤醒 3 次 ===")
print("   命中:",dict(H))
print("   设备写 %d  显示控制器写 %d  槽68 状态 %s"%(tot,dpu,state))
for (cl,r0),n in res.most_common(8):
    print("     服务类 0x%04X 返回 0x%08X x%d"%(cl,r0,n))
