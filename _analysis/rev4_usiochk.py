
"""确认 usio 设备与 0x30080014 的映射关系。"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
from k3ii.engine.cpu import Cpu
IMG=open("_analysis/p0_image.bin","rb").read()
c=Cpu(IMG, mode="strict", with_devices=True)
for d in c.router.devices:
    b=getattr(d,"base",0); s=getattr(d,"size",0)
    if b<=0x30080014<b+s:
        print("覆盖 0x30080014 的设备: name=%s driver=%s base=0x%08X size=0x%X"%(
            getattr(d,"name","?"), type(d).__name__, b, s))
        d.mem[0x14]=0x41
        print("   写入 mem[0x14]=0x41 后，word(0x14)=0x%08X" % d.word(0x14))
        break
# 直接读内存看
c.mu.mem_write(0x30080014, (0x41).to_bytes(1,"little"))
v=int.from_bytes(bytes(c.mu.mem_read(0x30080014,1)),"little")
print("通过 Unicorn 写读 0x30080014 = 0x%02X"%v)
