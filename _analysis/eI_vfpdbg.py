
import sys, os
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(here))
from unicorn.arm_const import UC_ARM_REG_FPEXC, UC_ARM_REG_PC
from k3ii.engine import snapshot as S
from k3ii.engine.cpu import Cpu
IMG = os.path.join(here, "p0_image.bin"); SNAP = os.path.join(os.path.dirname(here), "_checkpoints", "boot.k3s")
data = open(IMG,"rb").read()
cpu, _ = S.restore(data, S.read(SNAP), mode="strict", with_devices=True)
uc = cpu.mu
SCRATCH = 0x0F000000
uc.mem_map(SCRATCH, 0x1000)
uc.mem_write(SCRATCH, (0xEE300A00).to_bytes(4,"little") + (0xE12FFF1E).to_bytes(4,"little"))
uc.reg_write(UC_ARM_REG_FPEXC, 0x40000000)
print("FPEXC 读回 = 0x%08X" % uc.reg_read(UC_ARM_REG_FPEXC))
print("before: cpu.ins=%d vfp_skips=%d" % (cpu.ins, cpu.vfp_skips))
cpu._probing = True
r = cpu.run(entry=SCRATCH, max_ins=cpu.ins + 4)
print("run 返回 = %s" % (r,))
print("after: cpu.ins=%d vfp_skips=%d PC=0x%08X" % (cpu.ins, cpu.vfp_skips, uc.reg_read(UC_ARM_REG_PC)))
