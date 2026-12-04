import sys, collections
sys.path.insert(0,".")
import unicorn
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
img=open("_analysis/p0_image.bin","rb").read()
CH=0x40000
REGIONS=[0x02000000+i*CH for i in range((0x03000000-0x02000000)//CH)]
CANDS=[("gpio+0x54",0xD0002054),("gpio+0x0C",0xD000200C),("gpio+0x40",0xD0002040),
       ("clk-rst+0x10C",0xF810010C),("clk-rst+0x104",0xF8100104),("clk-rst+0x114",0xF8100114),
       ("pinmux+0x20",0xD0001020),("pinmux+0x30",0xD0001030),("hdmi+0x9",0x30018009)]
def run(addr, val, ins=20_000_000):
    c,_=S.restore(img, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
    uc=c.mu
    if addr is not None:
        uc.mem_write(addr, val.to_bytes(4,"little"))
    cnt=[0]
    for base in REGIONS:
        def mk(b):
            def on(ucx,a,s,u): cnt[0]+=1
            return on
        uc.hook_add(unicorn.UC_HOOK_CODE,mk(base),begin=base,end=base+CH-1)
    c.resume(c.ins+ins)
    return cnt[0]
base=run(None,0)
print("baseline total code hits = %d" % base, flush=True)
print("%-16s %12s %8s" % ("register -> 0xFFFFFFFF","total","ratio"))
for name,addr in CANDS:
    t=run(addr,0xFFFFFFFF)
    print("%-16s %12d %8.3f" % (name,t,t/base if base else 0), flush=True)
