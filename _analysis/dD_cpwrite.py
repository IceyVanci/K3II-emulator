
import sys, os
sys.path.insert(0,".")
import unicorn.arm_const as AC
from k3ii.engine.cpu import Cpu
img=open("_analysis/p0_image.bin","rb").read()
c=Cpu(img,mode="strict",with_devices=True); c.timer_enable=True
c.run(max_ins=8_000_000)
mu=c.mu
for name in ("UC_ARM_REG_C13_C0_2","UC_ARM_REG_C13_C0_3","UC_ARM_REG_C1_C0_2"):
    rid=getattr(AC,name)
    old=mu.reg_read(rid)
    try:
        mu.reg_write(rid, 0xDEADBEEF)
        back=mu.reg_read(rid)
        ok = back==0xDEADBEEF
        print("%-24s old=0x%08X write->0x%08X %s" % (name, old, back, "WRITABLE" if ok else "只读/无效"))
        if ok: mu.reg_write(rid, old)
        else:
            # 写不回来也要试一下能否恢复旧值
            mu.reg_write(rid, old)
            print("    恢复后=0x%08X" % mu.reg_read(rid))
    except Exception as e:
        print("%-24s old=0x%08X 写入失败 %s" % (name, old, type(e).__name__))
