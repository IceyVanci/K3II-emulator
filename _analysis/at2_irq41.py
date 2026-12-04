import sys, collections
sys.path.insert(0,".")
import unicorn
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
img=open("_analysis/p0_image.bin","rb").read()
def run(irq, ins=2_000_000):
    c,_=S.restore(img, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
    uc=c.mu
    top=collections.Counter()
    def on(ucx,a,s,u): top[a]+=1
    h=uc.hook_add(unicorn.UC_HOOK_CODE,on)
    if irq is not None:
        c._ic_pending(irq); c._pending_irq=irq
    c.resume(c.ins+ins)
    uc.hook_del(h)
    st=[uc.mem_read(0x409F8008+n*0xF0+0x3B,1)[0] for n in range(89)]
    return top, st
for irq in (None, 41, 42, 40):
    top,st=run(irq)
    tot=sum(top.values())
    print("irq=%-4s total=%-8d distinct PCs=%-6d top PC=0x%08X (x%d) states run/rdy/wait/dorm=%d/%d/%d/%d" % (
        str(irq),tot,len(top),top.most_common(1)[0][0],top.most_common(1)[0][1],
        st.count(0),st.count(1),st.count(2),st.count(8)), flush=True)
    print("     top5 PCs: %s" % [(hex(p),n) for p,n in top.most_common(5)])
