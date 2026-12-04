import sys
sys.path.insert(0,".")
import unicorn
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
img=open("_analysis/p0_image.bin","rb").read()
PROBE=0x0270C1DC
def run(inject, ins=20_000_000):
    c,_=S.restore(img, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
    uc=c.mu
    if inject:
        for i in range(210):
            uc.mem_write(0x40A01808+i*0x20+0x1C,(0xFFFFFFFF).to_bytes(4,"little"))
    n=[0]
    def on(ucx,a,s,u): n[0]+=1
    h=uc.hook_add(unicorn.UC_HOOK_CODE,on,begin=PROBE,end=PROBE)
    c.resume(c.ins+ins)
    uc.hook_del(h)
    return n[0]
b=run(False); w=run(True)
print("driver framework dispatches at 0x%08X in 20M:" % PROBE)
print("   baseline: %d" % b)
print("   injected: %d  (x%.2f)" % (w, (w/b) if b else 0))
