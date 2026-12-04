
import sys
sys.path.insert(0,".")
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S

img=open("_analysis/p0_image.bin","rb").read()
c=Cpu(img,mode="strict",with_devices=True,track_pages=True)
c.timer_enable=True
c.run(max_ins=1_000_000)
print("ins=%d pc=%08X" % (c.ins, c.mu.reg_read(UC_ARM_REG_PC)))
v=S.read_tpidrprw(c)
print("read_tpidrprw = 0x%08X" % v)
print("再读一次       = 0x%08X" % S.read_tpidrprw(c))
S.write_tpidrprw(c, 0x11112222)
print("写完读回       = 0x%08X" % S.read_tpidrprw(c))
S.write_tpidrprw(c, v)
print("恢复后读回     = 0x%08X (期望 0x%08X)" % (S.read_tpidrprw(c), v))
print("ins 有没有被污染: %d (期望 1000000)" % c.ins)

# 检查保存的 regs
regs=S.save_regs(c)
print("save_regs 里 TPIDRPRW = 0x%08X" % regs.get("TPIDRPRW", -1))

# 恢复流程
snap=S.save(c)
c2,_=S.restore(img,snap,mode="strict",with_devices=True)
print("恢复后 read_tpidrprw = 0x%08X" % S.read_tpidrprw(c2))
