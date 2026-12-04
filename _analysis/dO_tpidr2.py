
import sys
sys.path.insert(0,".")
import unicorn.arm_const as AC
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S

img=open("_analysis/p0_image.bin","rb").read()
c=Cpu(img,mode="strict",with_devices=True,track_pages=True)
c.timer_enable=True
c.run(max_ins=1_000_000)
snap=S.save(c)
print("save 中是否含 CP 寄存器:", [k for k in snap.regs if k.startswith("C") or k.startswith("FP")][:8])
print("C13_C0_3 = 0x%08X" % snap.regs.get("C13_C0_3", -1))
print("C13_C0_2 = 0x%08X" % snap.regs.get("C13_C0_2", -1))
print("C1_C0_2  = 0x%08X" % snap.regs.get("C1_C0_2", -1))

c2,_=S.restore(img,snap,mode="strict",with_devices=True)
print("恢复后 113 = 0x%08X" % c2.mu.reg_read(AC.UC_ARM_REG_C13_C0_3))

# 跑到 k=49 看 R4
c.resume(1_000_049); c2.resume(1_000_049)
print("k=49  R4  a=0x%08X  b=0x%08X" % (c.mu.reg_read(UC_ARM_REG_R4), c2.mu.reg_read(UC_ARM_REG_R4)))
print("k=49  113 a=0x%08X  b=0x%08X" % (c.mu.reg_read(AC.UC_ARM_REG_C13_C0_3), c2.mu.reg_read(AC.UC_ARM_REG_C13_C0_3)))

# 直接测试：写 113 能否改变 mrc c13,c0,4 的结果
c3=Cpu(img,mode="strict",with_devices=True)
c3.mu.reg_write(AC.UC_ARM_REG_C13_C0_3, 0x12345678)
print("写 113 之后读回 113 = 0x%08X" % c3.mu.reg_read(AC.UC_ARM_REG_C13_C0_3))
