
import sys, collections
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
img=open("_analysis/p0_image.bin","rb").read()
STK=0x0F001000; SENT=0x0F000FE0
BASE=0x409F8008; STRIDE=0xF0; N=29
c,_=S.restore(img, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
def states():
    return [uc.mem_read(BASE+n*STRIDE+0x3B,1)[0] for n in range(N)]
uc.mem_map(0x0F000000,0x2000)
uc.mem_write(SENT,(0xEAFFFFFE).to_bytes(4,"little"))
saved={r:uc.reg_read(r) for r in (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_LR,UC_ARM_REG_SP,UC_ARM_REG_CPSR)}
uc.reg_write(UC_ARM_REG_R0,2); uc.reg_write(UC_ARM_REG_R1,1)
uc.reg_write(UC_ARM_REG_LR,SENT); uc.reg_write(UC_ARM_REG_SP,STK)
hit={"v":False}
def on(ucx,a,s,u):
    if a==SENT and not hit["v"]:
        hit["v"]=True; ucx.emu_stop()
h=uc.hook_add(unicorn.UC_HOOK_CODE,on,begin=SENT,end=SENT)
c._probing=True
try: uc.emu_start(0x0213EBA4,0,0,200000)
finally:
    c._probing=False; uc.hook_del(h)
for r,v in saved.items(): uc.reg_write(r,v)
c.enable_tracking()
pcs=collections.Counter()
def onc(ucx,a,s,u): pcs[a]=pcs.get(a,0)+1
h2=uc.hook_add(unicorn.UC_HOOK_CODE,onc)
c.resume(c.ins+20_000_000)
uc.hook_del(h2)
st=states()
print("跑 2000 万条后: ins=%d PC=0x%08X stop=%s" % (c.ins, uc.reg_read(UC_ARM_REG_PC), c._stop_reason))
print("29 个任务状态:", " ".join("%02X"%s for s in st))
print("  状态 0(运行)=%d  1(就绪)=%d  2(等待)=%d  8(终止)=%d" % (
    st.count(0), st.count(1), st.count(2), st.count(8)))
code=sorted(p for p in pcs if 0x02000000<=p<0x03000000)
print("执行到的不同 PC: %d，代码范围 0x%08X..0x%08X" % (len(pcs), code[0], code[-1]))
print("显示区 0x02660000-0x02680000 PC 数:", len([p for p in code if 0x02660000<=p<0x02680000]))
print("显示入口 0x026C2550 执行过:", 0x026C2550 in pcs)
print("EMTsk 入口 0x02614458 执行过:", 0x02614458 in pcs)
snap=S.save(c,label="woken")
n=S.write("_checkpoints/woken.k3s", snap)
print("已保存 _checkpoints/woken.k3s (%.2f MB)" % (n/1048576))
