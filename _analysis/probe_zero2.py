
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)
print("regions:", [(hex(a), hex(b)) for a,b,_ in cpu.mu.mem_regions()][:6])
print("read@0:", bytes(cpu.mu.mem_read(0, 16)).hex())
print("read@8 :", bytes(cpu.mu.mem_read(8, 4)).hex())
print("vec target literal @0x28:", bytes(cpu.mu.mem_read(0x28, 4)).hex())
import unicorn
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_CPSR, UC_ARM_REG_R0
# manual: try executing from 0x00000008
mu = cpu.mu
try:
    mu.emu_start(0x00000008, 0, 0, 8)
    print("exec @0x08 OK, pc=", hex(mu.reg_read(UC_ARM_REG_PC)))
except Exception as e:
    print("exec @0x08 FAIL", type(e).__name__, e, "pc=", hex(mu.reg_read(UC_ARM_REG_PC)))
