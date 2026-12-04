# -*- coding: utf-8 -*-
"""s2_call.py —— 动态找 信号/等待 内核方法的间接调用点 (LR)"""
import sys, collections
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3,UC_ARM_REG_LR,UC_ARM_REG_PC)
from k3ii.engine import snapshot as S
OUT=open("_analysis/_s2call.txt","w",encoding="utf-8")
def P(*a):
    OUT.write(" ".join(str(x) for x in a)+"\n")
IMG=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
def u32(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
    except Exception: return None
N=int(sys.argv[1]) if len(sys.argv)>1 else 20_000_000
SIG=0x0212A7DC; WAI=0x0212A9C8; RST=0x0212A950; BLOCK=0x0213F3D8
rec=collections.Counter(); det=collections.defaultdict(list)
def mk(name):
    def cb(uc,address,size,user):
        lr=uc.reg_read(UC_ARM_REG_LR); r0=uc.reg_read(UC_ARM_REG_R0)
        h=u32(r0); m=u32(r0+4) if h is not None else None
        rec[(name,lr)]+=1
        if len(det[name])<300: det[name].append((c.ins,lr,r0,h,m))
    return cb
hooks=[]
for a,n in ((SIG,"SIGNAL"),(WAI,"WAIT"),(RST,"RESET"),(BLOCK,"BLOCK")):
    hooks.append(uc.hook_add(unicorn.UC_HOOK_CODE,mk(n),begin=a,end=a))
pc0=uc.reg_read(UC_ARM_REG_PC)
c.timer_enable=True; c._stop_reason=""
try: st=c.run(entry=pc0,max_ins=c.ins+N); stop=st["stop_reason"]
except Exception as e: stop=repr(e)[:120]
for h in hooks: uc.hook_del(h)
P("跑 %d 条 stop=%s 结束 ins=%d"%(N,stop,c.ins))
P("\n== (方法, 调用点LR) 计数 ==")
for (n,lr),k in rec.most_common(60): P("   %-7s from LR=0x%08X  x%d"%(n,lr,k))
for n in ("SIGNAL","WAIT","BLOCK","RESET"):
    P("\n== %s 前 40 条明细 (ins, LR, r0结构指针, [r0]=handle, [r0+4]=mask) =="%n)
    for r in det[n][:40]: P("   ins=%d LR=0x%08X r0=0x%08X h=%s mask=%s"%r)
OUT.close()
