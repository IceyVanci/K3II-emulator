import sys, collections
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
img=open("_analysis/p0_image.bin","rb").read()
TB=0x409F8008; STR=0xF0; IDLE=0x02151A30; STK=0x0F001000
def u32(uc,a): return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
def run(slots, ins=20_000_000):
    c,_=S.restore(img, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
    uc=c.mu
    uc.mem_map(0x0F000000,0x2000)
    for slot in slots:
        a=TB+slot*STR
        if uc.mem_read(a+0x3B,1)[0]!=2: continue
        d=u32(uc,a+0x40)
        if not (0x02000000<=d<0x03100000): continue
        saved={r:uc.reg_read(r) for r in (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_LR,UC_ARM_REG_SP,UC_ARM_REG_CPSR)}
        uc.reg_write(UC_ARM_REG_R0,a); uc.reg_write(UC_ARM_REG_R1,u32(uc,d))
        uc.reg_write(UC_ARM_REG_LR,IDLE); uc.reg_write(UC_ARM_REG_SP,STK)
        hit={"v":False}
        def on(ucx,ad,s,u):
            if ad==IDLE and not hit["v"]: hit["v"]=True; ucx.emu_stop()
        h=uc.hook_add(unicorn.UC_HOOK_CODE,on,begin=IDLE,end=IDLE)
        c._probing=True
        try: uc.emu_start(0x0213F068,0,0,200000)
        finally:
            c._probing=False; uc.hook_del(h)
        for r,v in saved.items(): uc.reg_write(r,v)
    n0=len(c.journal.records)
    pages=collections.Counter()
    def onp(ucx,ad,s,u): pages[ad>>12]+=1
    hp=uc.hook_add(unicorn.UC_HOOK_CODE,onp,begin=0x02710000,end=0x0271FFFF)
    c.resume(c.ins+ins)
    uc.hook_del(hp)
    recs=c.journal.records[n0:]
    dev=[r for r in recs if r.region not in ("irq","svc","UNMAPPED")]
    return sum(pages.values()), len(dev), dev[:8], uc
for label,slots in (("baseline",[]),("wake 74",[74]),("wake 66",[66]),("wake 66+74",[66,74])):
    n,nd,dev,uc=run(slots)
    print("%-12s display-region hits=%-8d device accesses=%-4d %s" % (label,n,nd,[(r.region,hex(r.addr)) for r in dev[:4]]))
