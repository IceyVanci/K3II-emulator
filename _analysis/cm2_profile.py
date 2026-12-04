
"""自动供位后长跑：看显示控制器写入的完整画像 + 是否出现层上传窗口写。"""
import sys, collections, json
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
SAT={}
def onread(uc,access,address,size,value,user):
    if 0x20000000<=address<0x30000000 and address not in SAT:
        SAT[address]=(uc.reg_read(UC_ARM_REG_PC),size)
        try: uc.mem_write(address,(b"\xff"*max(size,4)))
        except Exception: pass
K={0x02673390:"LV_init",0x02672CE0:"ctor",0x024F4D14:"upload",0x02673CA8:"spin",
   0x02666274:"alloc_call",0x024F4BC0:"disp_prog_a",0x024F4BDC:"disp_prog_b"}
H=collections.Counter(); D=collections.Counter(); UP=collections.Counter()
def p(uc,address,size,user):
    if address in K: H[K[address]]+=1
    if address==0x0213F3D8 and uc.reg_read(UC_ARM_REG_R0)==TB:
        uc.reg_write(UC_ARM_REG_R0,0); uc.reg_write(UC_ARM_REG_PC,uc.reg_read(UC_ARM_REG_LR))
def onw(uc,access,address,size,value,user):
    if 0x20800000<=address<0x20810000: D[(address,value)]+=1
    elif 0x20810000<=address<0x20830000: UP[(address,size)]+=1
uc.hook_add(unicorn.UC_HOOK_MEM_READ,onread)
hc=uc.hook_add(unicorn.UC_HOOK_CODE,p); uc.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw)
c.timer_enable=True; c._stop_reason=""
st=c.run(entry=pc0, max_ins=c.ins+100_000_000)
uc.hook_del(hc)
print("stop=%s ticks=%d"%(st["stop_reason"],st["timer_ticks"]))
print("关键点:",dict(H))
print("")
print("显示控制器控制寄存器写（去重 %d 种）："%len(D))
for (a,v),n in sorted(D.items()):
    print("   0x%08X <- 0x%08X  x%d"%(a,v,n))
print("")
print("上传窗口写：%d 次，涉及 %d 个地址"%(sum(UP.values()),len(UP)))
for (a,s),n in sorted(UP.items())[:12]:
    print("   0x%08X size=%d x%d"%(a,s,n))
print("槽68 状态=%s"%u8(TB+0x3B))
json.dump({"sat":{("0x%08X"%k):[("0x%08X"%v[0]),v[1]] for k,v in SAT.items()},
           "disp_writes":{("0x%08X"%a):[v,n] for (a,v),n in D.items()},
           "key":dict(H), "sat_count":len(SAT)},
          open("_analysis/lv_supply_profile.json","w",encoding="utf-8"), ensure_ascii=False, indent=1)
print("已写 _analysis/lv_supply_profile.json")
