
"""伪装等待态 make-ready 之后，直接从当前 PC 继续跑（不重置入口）。"""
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
def w32(a,v): uc.mem_write(a,(v&0xFFFFFFFF).to_bytes(4,"little"))
def w8(a,v): uc.mem_write(a,bytes([v&0xFF]))
TB68=0x409F8008+68*0xF0; TB89=0x409F8008+89*0xF0
STUB=0x0F000FF0; STK=0x0F0007F0
for base,size in ((0x0F000000,0x1000),(0x41900000,0x1000),(0x41910000,0x2000)):
    try: uc.mem_read(base,4)
    except Exception: uc.mem_map(base,size)
uc.mem_write(STUB,b"\xFE\xFF\xFF\xEA"); uc.mem_write(LVS,b"\x00"*0x10000)
uc.mem_write(0x41900000,b"\x00"*0x1000); uc.mem_write(0x41910000,b"\x00"*0x2000)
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
call(0x02662C04,[LVS],500_000)
w32(LVS+0x14,0x41900000); w32(0x41900008,0x026743B0)
sp=u32(TB68+0xE0); w32(sp,LVS+0x14); w32(sp+0x54,0x026743B0)
call(0x0213F068,[TB68,0],300_000)
c.timer_enable=True; c._stop_reason=""
try: c.run(entry=pc0,max_ins=c.ins+8_000_000)
except Exception: pass
# 只跑槽 89：先装钩子再 make-ready
SP89=0x41911000
w32(TB89+0xE0,SP89)
for k in range(0,0x60,4): w32(SP89+k,0)
w32(SP89+0x00,LVS+0x14); w32(SP89+0x48,0x60000113); w32(SP89+0x54,0x0270C1DC)
w32(TB89+0x00,TB89); w32(TB89+0x04,TB89)
FLAGS=0x41900F00; w32(FLAGS,0xFFFFFFFF); w32(TB89+0x50,FLAGS)
w8(TB89+0x3B,2)
K={0x02673390:"LV_init",0x026743B0:"lv_main",0x0270C1DC:"thunk"}
R=collections.Counter(); H=collections.Counter(); last=collections.deque(maxlen=24)
def pr(uc,a,s,user):
    R[a>>12]+=1; last.append(a)
    if a in K: H[K[a]]+=1
hh=uc.hook_add(unicorn.UC_HOOK_CODE,pr)
uc.reg_write(UC_ARM_REG_CPSR,cpsr0|0x80); uc.reg_write(UC_ARM_REG_LR,STUB); uc.reg_write(UC_ARM_REG_SP,STK)
uc.reg_write(UC_ARM_REG_R0,TB89); uc.reg_write(UC_ARM_REG_R1,0xFFFFFFFF)
c.max_ins=c.ins+300_000; c._stop_reason=""
c.run(entry=0x0213F068,max_ins=c.max_ins)
# 现在内核应该已经切到任务；继续跑
cur=uc.reg_read(UC_ARM_REG_PC)
print("切换后 PC=0x%08X 槽89状态=%s LR=0x%08X"%(cur,u8(TB89+0x3B),uc.reg_read(UC_ARM_REG_LR)))
c.max_ins=c.ins+5_000_000; c._stop_reason=""
try:
    st=c.run(entry=cur,max_ins=c.max_ins)
    print("续跑: stop=%s ins=%d"%(st["stop_reason"],st["instructions"]))
except Exception as e:
    print("续跑异常:",type(e).__name__,e)
uc.hook_del(hh)
print("关键点:",dict(H))
print("最热页:", ", ".join("0x%05X000:%d"%(p,n) for p,n in R.most_common(8)))
print("最后 PC:", ", ".join("0x%08X"%x for x in last))
print("槽68=%s 槽89=%s"%(u8(TB68+0x3B),u8(TB89+0x3B)))
