
"""把 0x2002 区块的完整访问画像存成 JSON，并按偏移分组。"""
import sys, collections, json
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_LR,UC_ARM_REG_PC,UC_ARM_REG_SP,UC_ARM_REG_CPSR)
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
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
SAT=set(); R=collections.Counter(); Wr=collections.Counter()
def onr(uc,access,address,size,value,user):
    if 0x20000000<=address<0x30000000:
        if address not in SAT:
            SAT.add(address)
            try: uc.mem_write(address,(b"\xff"*max(size,4)))
            except Exception: pass
    if 0x20000000<=address<0x20030000:
        R[(address,uc.reg_read(UC_ARM_REG_PC))]+=1
def onw(uc,access,address,size,value,user):
    if 0x20000000<=address<0x20030000:
        Wr[(address,value,uc.reg_read(UC_ARM_REG_PC))]+=1
def p(uc,address,size,user):
    if address==0x0213F3D8 and uc.reg_read(UC_ARM_REG_R0)==TB:
        uc.reg_write(UC_ARM_REG_R0,0); uc.reg_write(UC_ARM_REG_PC,uc.reg_read(UC_ARM_REG_LR))
uc.hook_add(unicorn.UC_HOOK_MEM_READ,onr); uc.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw)
hc=uc.hook_add(unicorn.UC_HOOK_CODE,p)
c.timer_enable=True; c._stop_reason=""
st=c.run(entry=pc0, max_ins=c.ins+15_000_000)
uc.hook_del(hc)
grp=collections.Counter()
for a,_ in R: grp[a>>8]+=1
for a,_,_ in Wr: grp[a>>8]+=1
print("0x20000000-0x2002FFFF 区块按 256 字节分组（组基址 -> 访问到的地址数）：")
for g,n in sorted(grp.items()):
    print("   0x%08X  %d"%(g<<8,n))
json.dump({"reads":{("0x%08X"%a):[("0x%08X"%p_),n] for (a,p_),n in R.items()},
           "writes":{("0x%08X"%a):[[("0x%08X"%v),("0x%08X"%p_),n]] for (a,v,p_),n in Wr.items()},
           "sat":{("0x%08X"%a):1 for a in SAT}},
          open("_analysis/blk2002_profile.json","w",encoding="utf-8"), ensure_ascii=False, indent=1)
print("已写 _analysis/blk2002_profile.json")
