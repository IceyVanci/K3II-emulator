
import sys
sys.path.insert(0,".")
import unicorn.arm_const as AC
from k3ii.engine.cpu import Cpu
img=open("_analysis/p0_image.bin","rb").read()
c=Cpu(img,mode="strict",with_devices=True); c.timer_enable=True
c.run(max_ins=8_000_000)
names=[n for n in dir(AC) if n.startswith("UC_ARM_REG_C") and n[11].isdigit()]
print("CP-ish names:", names)
for n in names:
    rid=getattr(AC,n)
    try:
        v=c.mu.reg_read(rid)
        print("  %-28s = 0x%08X" % (n, v))
    except Exception as e:
        print("  %-28s  读取失败 %s" % (n, type(e).__name__))
