import sys
sys.path.insert(0,".")
import unicorn
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
img=open("_analysis/p0_image.bin","rb").read()
LO=0x40A01808; N=210; ST=0x20; TARGET=0x02510000
def trial(idx_list, ins=20_000_000):
    c,_=S.restore(img, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
    uc=c.mu
    for i in idx_list:
        uc.mem_write(LO+i*ST+0x1C, (0xFFFFFFFF).to_bytes(4,"little"))
    hit={"v":False}
    def on(ucx,a,s,u):
        hit["v"]=True; ucx.emu_stop()
    h=uc.hook_add(unicorn.UC_HOOK_CODE,on,begin=TARGET,end=TARGET)
    
    try: c.resume(c.ins+ins)
    except Exception: pass
    uc.hook_del(h)
    return hit["v"]
allidx=list(range(N))
print("all 210 ->", trial(allidx), flush=True)
lo_idx=allidx
while len(lo_idx)>1:
    mid=len(lo_idx)//2
    a=lo_idx[:mid]; b=lo_idx[mid:]
    if trial(a): lo_idx=a
    elif trial(b): lo_idx=b
    else:
        print("neither half alone works -> needs combination; giving up split"); break
    print("narrowed to %d entries: %s" % (len(lo_idx), lo_idx[:8]), flush=True)
print("final candidates:", lo_idx)
