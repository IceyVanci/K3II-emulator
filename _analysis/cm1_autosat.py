
"""LV 就绪位自动发现：LV 任务读到的每个外设寄存器先记录、再置全 1，看能推进多远。"""
import sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_LR,UC_ARM_REG_PC,UC_ARM_REG_SP,UC_ARM_REG_CPSR)
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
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
SAT={}       # addr -> (first_pc, first_count)
SEEN=collections.Counter()
def onread(uc,access,address,size,value,user):
    if 0x20000000<=address<0x30000000:
        if address not in SAT:
            SAT[address]=(uc.reg_read(UC_ARM_REG_PC),size)
            # 置全 1，让下一次读看到"就绪"
            try:
                n=max(size,4)
                uc.mem_write(address, (b"\xff"*n))
            except Exception: pass
        SEEN[address]+=1
K={0x02673390:"LV_init",0x02672CE0:"ctor",0x024F4D14:"upload",0x02673CA8:"spin",
   0x02666274:"alloc_call",0x026737A4:"ctor_call"}
H=collections.Counter(); D=collections.Counter()
def p(uc,address,size,user):
    if address in K: H[K[address]]+=1
    if address==0x0213F3D8 and uc.reg_read(UC_ARM_REG_R0)==TB:
        uc.reg_write(UC_ARM_REG_R0,0); uc.reg_write(UC_ARM_REG_PC,uc.reg_read(UC_ARM_REG_LR))
def onw(uc,access,address,size,value,user):
    if 0x20800000<=address<0x20830000: D[(address,value)]+=1
uc.hook_add(unicorn.UC_HOOK_MEM_READ,onread)
hc=uc.hook_add(unicorn.UC_HOOK_CODE,p); uc.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw)
c.timer_enable=True; c._stop_reason=""
st=c.run(entry=pc0, max_ins=c.ins+30_000_000)
uc.hook_del(hc)
print("stop=%s"%st["stop_reason"])
print("关键点:",dict(H))
print("显示控制器写 %d 次:"%sum(D.values()))
for (a,v),n in D.most_common(10):
    print("   0x%08X <- 0x%08X x%d"%(a,v,n))
print("")
print("被自动置全1的外设寄存器 %d 个："%len(SAT))
for a,(pcv,sz) in sorted(SAT.items()):
    print("   0x%08X size=%d 首次读 pc=0x%08X 读次数=%d"%(a,sz,pcv,SEEN[a]))
print("槽68 状态=%s"%u8(TB+0x3B))
