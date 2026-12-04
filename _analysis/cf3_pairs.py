
"""逐次关联：0x804D 每次调用走了哪个错误出口、返回什么。"""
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
STUB=0x0F000FF0; STK=0x0F000F00
try: uc.mem_read(0x0F000000,4)
except Exception: uc.mem_map(0x0F000000,0x1000)
uc.mem_write(STUB, b"\xFE\xFF\xFF\xEA")
uc.mem_write(LVS, b"\x00"*0x10000)
base=uc.reg_read(UC_ARM_REG_CPSR)
def call(entry,args=(),limit=2000000):
    o={"ok":False}
    def p0(uc,address,size,user):
        if address==STUB: o["ok"]=True; unicorn.Uc.emu_stop(uc)
    h=uc.hook_add(unicorn.UC_HOOK_CODE,p0)
    c._pending_irq=None; c._irq_due=False; c._due_irq=None; c._wfi_resume=None
    c.timer_enable=False; c.irq_period=0
    uc.reg_write(UC_ARM_REG_CPSR,base|0x80)
    uc.reg_write(UC_ARM_REG_LR,STUB); uc.reg_write(UC_ARM_REG_SP,STK)
    for i,a in enumerate(args): uc.reg_write([UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3][i],a)
    c.max_ins=c.ins+limit; c._stop_reason=""
    st=c.run(entry=entry, max_ins=c.max_ins)
    uc.hook_del(h)
    return o["ok"], st["stop_reason"]
call(0x02662C04,[LVS],limit=500000); call(0x02672CE0,[LVS,0],limit=3000000)
uc.mem_write(LVS+0x97A3, b"\x00")
SITES={0x0212E944:"id_range",0x0212E948:"load_FFEE",0x0212E96C:"sb_err(FFEF)",
       0x0212E9C4:"state_err(FFE7)",0x0212E9D0:"pass",0x0212E9D8:"load_FFD6"}
cur=collections.Counter(); pairs=collections.Counter(); pend={}
def p(uc,address,size,user):
    if address in SITES: cur[SITES[address]]+=1
    if address==0x02544CB8: pend["r1"]=uc.reg_read(UC_ARM_REG_R1)
    elif address==0x02544CBC:
        v=pend.pop("r1",None)
        if v is not None and ((v>>16)&0xFFFF)==0x804D:
            pairs[(uc.reg_read(UC_ARM_REG_R0), tuple(sorted(cur.items())))]+=1
            cur.clear()
h=uc.hook_add(unicorn.UC_HOOK_CODE,p)
call(0x02673390,[LVS],limit=3_000_000)
uc.hook_del(h)
print("0x804D 的 (返回值, 经过的出口) 组合：")
for (ret,path),n in pairs.most_common(8):
    print("   返回 0x%08X  路径 %s  x%d"%(ret,path,n))
