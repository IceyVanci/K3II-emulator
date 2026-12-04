
"""保持 desc[0]=帧缓冲地址 与 desc[1]=512，逐个改变其它字段，看哪些能传到控制器。"""
import sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3,
                               UC_ARM_REG_LR,UC_ARM_REG_PC,UC_ARM_REG_SP,UC_ARM_REG_CPSR)
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
STUB=0x0F000FF0; STK=0x0F0007F0
TAB=0x404A7900
BASE=[0x20A00000, 512, 368, 2048, 0, 0, 0, 0]
def trial(changes, n=8_000_000):
    c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
    uc=c.mu
    def w32(a,v): uc.mem_write(a,(v&0xFFFFFFFF).to_bytes(4,"little"))
    try: uc.mem_read(0x0F000000,4)
    except Exception: uc.mem_map(0x0F000000,0x1000)
    uc.mem_write(STUB,b"\xFE\xFF\xFF\xEA")
    pc0=uc.reg_read(UC_ARM_REG_PC); cpsr0=uc.reg_read(UC_ARM_REG_CPSR)
    def call(entry,args=(),limit=2_000_000):
        done={"ok":False}
        def p0(uc,a,s,user):
            if a==STUB: done["ok"]=True; unicorn.Uc.emu_stop(uc)
        h=uc.hook_add(unicorn.UC_HOOK_CODE,p0)
        c._pending_irq=None; c._irq_due=False; c._due_irq=None; c._wfi_resume=None
        c.timer_enable=False; c.irq_period=0
        uc.reg_write(UC_ARM_REG_CPSR,cpsr0|0x80); uc.reg_write(UC_ARM_REG_LR,STUB); uc.reg_write(UC_ARM_REG_SP,STK)
        for i,a in enumerate(args): uc.reg_write([UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3][i],a)
        c.max_ins=c.ins+limit; c._stop_reason=""
        c.run(entry=entry,max_ins=c.max_ins)
        uc.hook_del(h)
        uc.reg_write(UC_ARM_REG_SP,0x409F7FF8); uc.reg_write(UC_ARM_REG_CPSR,cpsr0)
        return done["ok"]
    d=list(BASE)
    for i,v in changes.items(): d[i]=v
    for i,v in enumerate(d): w32(TAB+i*4, v)
    W=collections.Counter()
    def onw(uc,access,address,size,value,user):
        if 0x20800000<=address<0x20830000: W[(address,value)]+=1
    uc.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw)
    for slot in (66,67,68):
        call(0x0213F068,[0x409F8008+slot*0xF0,0],300_000)
    c.timer_enable=True; c._stop_reason=""
    try: c.run(entry=pc0,max_ins=c.ins+n)
    except Exception: pass
    return W
base=trial({})
print("基线（[0x20A00000,512,368,2048,0,0,0,0]）：")
for (a,v),n in sorted(base.items())[:12]:
    print("   0x%08X <- 0x%08X x%d"%(a,v,n))
print("")
for i in range(1,8):
    mk=0xAB000000|(i+1)
    W=trial({i:mk})
    hit=[(a,v,n) for (a,v),n in W.items() if v==mk or (v & 0xFFFF)==(mk&0xFFFF)]
    diff=[(a,v,n) for (a,v),n in W.items() if (a,v) not in base]
    print("改字段[%d]=0x%08X → 标记命中=%s  差异=%s"%(i,mk,[hex(a) for a,_,_ in hit][:3],[(hex(a),hex(v)) for a,v,_ in diff][:3]))
