
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
from unicorn.arm_const import UC_ARM_REG_PC
img = open("_analysis/p0_image.bin","rb").read()

def trial(mu, tag, size=2):
    try:
        mu.emu_start(0x00000008, 0, 0, size)
        print("%-24s OK pc=%08X" % (tag, mu.reg_read(UC_ARM_REG_PC)))
    except Exception as e:
        print("%-24s FAIL %s pc=%08X" % (tag, e, mu.reg_read(UC_ARM_REG_PC)))

cpu = Cpu(img, mode="strict", with_devices=False)
cpu.max_ins = 99999
trial(cpu.mu, "with_devices=False")
print("regions", [(hex(a),hex(b)) for a,b,_ in cpu.mu.mem_regions()])

cpu2 = Cpu(img, mode="strict", with_devices=True)
cpu2.max_ins = 99999
print("regions2", [(hex(a),hex(b)) for a,b,_ in cpu2.mu.mem_regions()])
trial(cpu2.mu, "with_devices=True")
