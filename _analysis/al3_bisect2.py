import sys
sys.path.insert(0,".")
import unicorn
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
img=open("_analysis/p0_image.bin","rb").read()
LO=0x40A01808; N=210; ST=0x20; PLO=0x02510000; PHI=0x02510FFF
def trial(idx_list, ins=20_000_000):
    c,_=S.restore(img, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
    uc=c.mu
    for i in idx_list:
        uc.mem_write(LO+i*ST+0x1C, (0xFFFFFFFF).to_bytes(4,"little"))
    hit={"v":False}
    def on(ucx,a,s,u):
        hit["v"]=True; ucx.emu_stop()
    h=uc.hook_add(unicorn.UC_HOOK_CODE,on,begin=PLO,end=PHI)
    try: c.resume(c.ins+ins)
    except Exception: pass
    uc.hook_del(h)
    return hit["v"]
print("none ->", trial([]), flush=True)
print("all  ->", trial(list(range(N))), flush=True)
