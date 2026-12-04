
"""rev61：把 [0x4041E878+4] 指向一个可用的内核事件对象，并持续 post，看呈现泵能否提层。"""
import sys, collections, hashlib, struct, zlib
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import (UC_ARM_REG_PC,UC_ARM_REG_LR,UC_ARM_REG_SP,UC_ARM_REG_CPSR,
                               UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3)
from k3ii.engine import snapshot as S
STUB=0x0F000FF0; STK=0x0F0007F0; PARAM=0x0F000E00
EVT=0x40A02B28          # LV 用的事件对象（句柄 0x9A），先借来当 DPU 完成事件
DRV=0x4041E878
IMG=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
def u32(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
    except Exception: return None
def u8(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,1)),"little")
    except Exception: return None
def w32(a,v): uc.mem_write(a,(v&0xFFFFFFFF).to_bytes(4,"little"))
try: uc.mem_read(0x0F000000,4)
except Exception: uc.mem_map(0x0F000000,0x1000)
uc.mem_write(STUB,b"\xFE\xFF\xFF\xEA")
pc0=uc.reg_read(UC_ARM_REG_PC); cpsr0=uc.reg_read(UC_ARM_REG_CPSR)
def call(entry,args=(),limit=800_000):
    done={"ok":False}
    def p0(uc,a,s,user):
        if a==STUB: done["ok"]=True; unicorn.Uc.emu_stop(uc)
    h=uc.hook_add(unicorn.UC_HOOK_CODE,p0)
    c._pending_irq=None; c._irq_due=False; c._due_irq=None; c._wfi_resume=None
    c.timer_enable=False; c.irq_period=0
    uc.reg_write(UC_ARM_REG_CPSR,cpsr0|0x80); uc.reg_write(UC_ARM_REG_LR,STUB); uc.reg_write(UC_ARM_REG_SP,STK)
    for i,a in enumerate(args[:4]): uc.reg_write([UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3][i],a)
    c.max_ins=c.ins+limit; c._stop_reason=""
    c.run(entry=entry,max_ins=c.max_ins)
    uc.hook_del(h)
    uc.reg_write(UC_ARM_REG_CPSR,cpsr0); uc.reg_write(UC_ARM_REG_SP,0x409F7FF8)
    return done["ok"]

T66=0x409F8008+66*0xF0
# 先造出 LV 的事件对象（借来当 DPU 事件）——用 LVS 初始化会消耗时间，这里直接用检查点里已有的
print("事件对象 0x%08X 句柄=0x%X"%(EVT,u32(EVT+8) or 0), flush=True)
w32(DRV+4,EVT)                       # ★ 让取帧路径等这个对象
w32(DRV+0,0)                         # 通道号等字段给个干净值
print("已把 [0x4041E878+4] = 0x%08X"%(u32(DRV+4) or 0), flush=True)

W={"present循环":0x02714DB0,"图层提交":0x02714D8C,"描述符":0x024B70D4,"编程DPU":0x024F3C20,
   "取帧":0x024F405C,"等待":0x024FAC28,"帧更新":0x02714C5C}
H=collections.Counter(); DPUW=collections.Counter(); LAYW=collections.Counter()
WP=collections.Counter()
def onw(uc,access,address,size,value,user):
    if 0x20800000<=address<0x20830000:
        DPUW[(address,value)]+=1
        try: WP[(uc.reg_read(UC_ARM_REG_PC),address)]+=1
        except Exception: pass
    if 0x404A7800<=address<0x404A7A80: LAYW[(address,value)]+=1
def oncode(uc,address,size,user):
    n=W.get(address)
    if n is not None: H[n]+=1
uc.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw)
uc.hook_add(unicorn.UC_HOOK_CODE,oncode)
print("唤醒槽66:", call(0x0213F068,[T66,0],300_000), "状态=",u8(T66+0x3B), flush=True)
c.timer_enable=True; c._stop_reason=""
for rnd in range(1,8):
    try: st=c.run(entry=pc0,max_ins=c.ins+4_000_000); stop=st["stop_reason"]
    except Exception as e: stop="err:"+repr(e)[:60]
    print("轮%d stop=%-16s 槽66=%s 命中=%s 显示写=%d 层表写=%d"%(
        rnd,stop,u8(T66+0x3B),dict(H),sum(DPUW.values()),sum(LAYW.values())), flush=True)
    if sum(LAYW.values())>0:
        print("*** 层表被写！***", flush=True); break
    if stop=="strict-unknown-access":
        ent=[e for e in c.journal.records if getattr(e,"reason","")=="strict-reject"]
        if ent:
            e=ent[-1]; print("   ★ 未映射 pc=0x%08X addr=0x%08X"%(getattr(e,"pc",0),getattr(e,"addr",0)), flush=True)
        break
    # 每轮补一次事件，让等待能过
    w32(PARAM,u32(EVT+8) or 0); w32(PARAM+4,0xFFFFFFFF)
    call(0x0212A7DC,[PARAM],200_000)
for (a,v),n in sorted(LAYW.items())[:10]: print("   层表 0x%08X <- 0x%08X x%d"%(a,v,n))
for (pc,a),n in WP.most_common(6): print("   显示写 pc=0x%08X -> 0x%08X x%d"%(pc,a,n))
