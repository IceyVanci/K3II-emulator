
"""旧检查点在新板级（DPU 拆分后）下还能不能用？"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
# 看 DPU 设备是否存在、其内存范围
names=[]
for d in c.router.devices:
    names.append((getattr(d,"driver",None) or type(d).__name__, hex(getattr(d,"base",0)), hex(getattr(d,"size",0))))
print("设备（前 40）:")
for n in names[:40]: print("   ",n)
print("")
print("c.ins =",c.ins)
# 往 DPU 区间写一个值再读回，看落到哪个设备
for addr in (0x20800500,0x20810000,0x20850000,0x20870000):
    try:
        uc.mem_write(addr,(0x5A5A0000+addr).to_bytes(4,"little"))
        v=int.from_bytes(bytes(uc.mem_read(addr,4)),"little")
        ok = (v == (0x5A5A0000+addr)&0xFFFFFFFF)
        print("   0x%08X 写读%s"%(addr,"一致" if ok else "不一致(0x%08X)"%v))
    except Exception as e:
        print("   0x%08X 访问失败: %s"%(addr,e))
