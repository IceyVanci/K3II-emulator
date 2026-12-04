
"""验证新检查点：设备列表里不应再有 jumbo 0x20070000/0x810000。"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
print("c.ins =",c.ins)
hits=[]
for d in c.router.devices:
    b=getattr(d,"base",0); z=getattr(d,"size",0)
    if 0x20070000<=b<0x20880000: hits.append((type(d).__name__,hex(b),hex(z)))
print("0x20070000 段相关设备：")
for h in hits: print("   ",h)
print("设备总数 =",len(c.router.devices))
# DPU 捕获是否可用
dpu=[d for d in c.router.devices if type(d).__name__=="DpuDevice"]
print("DpuDevice 数量 =",len(dpu))
if dpu:
    uc.mem_write(0x20811000,(0xDEADBEEF).to_bytes(4,"little"))
    print("   写入后 capture 条数 =",len(dpu[0].capture))
