
import sys
sys.path.insert(0,".")
import unicorn.arm_const as AC
from k3ii.engine.cpu import Cpu
img=open("_analysis/p0_image.bin","rb").read()
c=Cpu(img,mode="strict",with_devices=True); c.timer_enable=True
c.run(max_ins=8_000_000)
names=[n for n in dir(AC) if n.startswith("UC_ARM_REG_") and "_C" in n]
print("names:", len(names))
for n in names:
    rid=getattr(AC,n)
    try:
        v=c.mu.reg_read(rid)
        print("  %-30s id=%-4d = 0x%08X" % (n, rid, v))
    except Exception as e:
        print("  %-30s id=%-4d 读取失败 %s" % (n, rid, type(e).__name__))
