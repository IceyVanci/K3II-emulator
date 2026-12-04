
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn import arm_const as A
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="discovery", with_devices=True)
cpu.timer_enable = True
cpu.timer_irq = 27
dev = [d for d in cpu.router.devices if d.base == 0xF8100000][0]
orig = cpu._ic_pending
def patched(n):
    orig(n)
    try:
        g = int.from_bytes(bytes(cpu.mu.mem_read(0xF810010C, 4)), "little")
    except Exception as e:
        g = -1
    print("   _ic_pending(%d): dev.pending=%d dev.word(0x10C)=0x%08X guest=0x%08X" % (
        n, getattr(dev, "pending", -1), dev.word(0x10C), g & 0xFFFFFFFF))
cpu._ic_pending = patched
st = cpu.run(max_ins=900000)
print("ins=%d taken=%d" % (st["instructions"], st["irq"]["taken"]))
