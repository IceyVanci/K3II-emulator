
import sys, collections
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="discovery", with_devices=True)
cpu.router.log_limit = 100000
cpu.run(max_ins=4000000)
print("writes into 0xF8100000..0xF8100FFF:")
for pc, addr, val, size in cpu.router.log:
    if 0xF8100000 <= addr < 0xF8101000:
        print("   pc=%08X off=0x%03X val=%08X size=%d" % (pc, addr-0xF8100000, val, size))
