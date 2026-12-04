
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
try:
    st=c.run(entry=pc0,max_ins=c.ins+8_000_000)
    print("8M 运行: stop=%s ins=%d"%(st["stop_reason"],st["instructions"]))
except Exception as e:
    print("8M 异常:",type(e).__name__)
# 直接改状态字节为就绪，不走 make-ready
u8v=u8(TB89+0x3B)
print("槽89 状态（造帧前）=",u8v)
SP89=0x41911000
w32(TB89+0xE0,SP89)
for k in range(0,0x60,4): w32(SP89+k,0)
w32(SP89+0x00,LVS+0x14); w32(SP89+0x48,0x60000113); w32(SP89+0x54,0x0270C1DC)
ok=call(0x0213F068,[TB89,0],300_000)
print("make-ready 返回",ok,"状态=",u8(TB89+0x3B))
R=collections.Counter()
def pr(uc,a,s,user): R[a>>12]+=1
hh=uc.hook_add(unicorn.UC_HOOK_CODE,pr)
try:
    st=c.run(entry=pc0,max_ins=c.ins+20_000_000)
    print("20M 运行: stop=%s ins=%d"%(st["stop_reason"],st["instructions"]))
except Exception as e:
    print("20M 异常:",type(e).__name__,e)
uc.hook_del(hh)
print("执行页数 =",len(R), " 总样本 =",sum(R.values()))
print("0x0270C 页 =",R.get(0x0270C,0)," 0x02674 页 =",R.get(0x02674,0))
print("槽68=%s 槽89=%s"%(u8(TB68+0x3B),u8(TB89+0x3B)))
