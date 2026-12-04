import sys, collections
sys.path.insert(0,".")
import unicorn
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
img=open("_analysis/p0_image.bin","rb").read()
CH=0x40000
REGIONS=[0x02000000+i*CH for i in range((0x03000000-0x02000000)//CH)]
def build():
    c,_=S.restore(img, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
    return c
c0=build()
clk=[d for d in c0.router.devices if d.base==0xF8100000]
enabled=[]
if clk and hasattr(clk[0],"line_enabled"):
    enabled=[i for i in range(256) if clk[0].line_enabled(i)]
print("enabled IRQ lines: %d -> %s" % (len(enabled),enabled[:40]), flush=True)
def run(irq, ins=5_000_000, chunk=500_000):
    c=build(); uc=c.mu
    cnt=[0]
    for base in REGIONS:
        def mk(b):
            def on(ucx,a,s,u): cnt[0]+=1
            return on
        uc.hook_add(unicorn.UC_HOOK_CODE,mk(base),begin=base,end=base+CH-1)
    done=0
    while done<ins:
        if irq is not None:
            try:
                c._ic_pending(irq); c._pending_irq=irq
            except Exception: pass
        c.resume(c.ins+chunk); done+=chunk
    return cnt[0]
base=run(None)
print("baseline code hits in 5M = %d" % base, flush=True)
res=[]
for irq in enabled:
    t=run(irq)
    res.append((t/base if base else 0, irq, t))
    if t>base*1.05 or t<base*0.95:
        print("   IRQ %-4d hits=%-9d ratio=%.3f" % (irq,t,t/base), flush=True)
res.sort(reverse=True)
print(""); print("top 10 by ratio:")
for r,irq,t in res[:10]: print("   IRQ %-4d hits=%-9d ratio=%.3f" % (irq,t,r))
print("\nbottom 5:")
for r,irq,t in res[-5:]: print("   IRQ %-4d hits=%-9d ratio=%.3f" % (irq,t,r))
