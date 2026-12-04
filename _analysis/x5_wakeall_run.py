
import sys, collections
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
img=open("_analysis/p0_image.bin","rb").read()
BASE=0x409F8008; STRIDE=0xF0
STK=0x0F001000; SENT=0x0F000FE0
c,_=S.restore(img, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
def u32(a): return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
uc.mem_map(0x0F000000,0x2000); uc.mem_write(SENT,(0xEAFFFFFE).to_bytes(4,"little"))
def call_fn(pc, args):
    saved={r:uc.reg_read(r) for r in (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_LR,UC_ARM_REG_SP,UC_ARM_REG_CPSR)}
    for i,v in enumerate(args): uc.reg_write(UC_ARM_REG_R0+i, v)
    uc.reg_write(UC_ARM_REG_LR,SENT); uc.reg_write(UC_ARM_REG_SP,STK)
    st={"v":False}
    def on(ucx,a_,s,u):
        if a_==SENT and not st["v"]: st["v"]=True; ucx.emu_stop()
    h=uc.hook_add(unicorn.UC_HOOK_CODE,on,begin=SENT,end=SENT)
    c._probing=True
    try: uc.emu_start(pc,0,0,200000)
    finally:
        c._probing=False; uc.hook_del(h)
    for r,v in saved.items(): uc.reg_write(r,v)
for n in range(2,29):
    a=BASE+n*STRIDE
    if uc.mem_read(a+0x3B,1)[0]!=2: continue
    d=u32(a+0x40)
    if not (0x02000000<=d<0x03100000): continue
    call_fn(0x0213F068,(a,u32(d)))
c.enable_tracking()
pcs=collections.Counter()
devs=set()
def onc(ucx,a_,s,u): pcs[a_]=pcs.get(a_,0)+1
h2=uc.hook_add(unicorn.UC_HOOK_CODE,onc)
c.resume(c.ins+20_000_000)
uc.hook_del(h2)
st=[uc.mem_read(BASE+n*STRIDE+0x3B,1)[0] for n in range(29)]
print("跑 2000 万条后: ins=%d PC=0x%08X stop=%s" % (c.ins, uc.reg_read(UC_ARM_REG_PC), c._stop_reason))
print("29 任务状态:", " ".join("%02X"%s for s in st))
print("  运行=%d 就绪=%d 等待=%d 终止=%d" % (st.count(0),st.count(1),st.count(2),st.count(8)))
code=sorted(p for p in pcs if 0x02000000<=p<0x03000000)
print("不同 PC: %d，代码范围 0x%08X..0x%08X" % (len(pcs), code[0], code[-1]))
print("显示区 0x02660000-0x02680000 PC 数:", len([p for p in code if 0x02660000<=p<0x02680000]))
print("显示入口 0x026C2550 执行过:", 0x026C2550 in pcs)
print("EMTsk 主循环 0x02614458 执行过:", 0x02614458 in pcs)
n=S.write("_checkpoints/allwake.k3s", S.save(c,label="allwake"))
print("已保存 _checkpoints/allwake.k3s (%.2f MB)" % (n/1048576))
