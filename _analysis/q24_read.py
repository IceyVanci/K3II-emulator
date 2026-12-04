
import sys, collections
sys.path.insert(0, ".")
import unicorn
from unicorn import UC_MEM_READ, UC_HOOK_MEM_READ
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu

img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)
cpu.timer_enable = True
reads = collections.Counter()
vals = collections.Counter()
first = []
def on_read(uc, access, address, size, value, user):
    if 0x20040000 <= address < 0x20040200:
        off = address - 0x20040000
        reads[off] += 1
        try:
            v = int.from_bytes(uc.mem_read(address, size), "little")
        except Exception:
            v = None
        vals[(off, v)] += 1
        if len(first) < 6:
            first.append((cpu.ins, address, v, uc.reg_read(UC_ARM_REG_PC)))
cpu.mu.hook_add(UC_HOOK_MEM_READ, on_read)
st = cpu.run(max_ins=6000000)
print("ins", st["instructions"], "console", repr(st["console"][:60]))
print("reads by offset:", reads.most_common(10))
print("distinct (off,value):", vals.most_common(8))
print("first reads:")
for x in first:
    print("   ins=%d addr=0x%08X val=%s pc=0x%08X" % x)
# 直接读 0x20040024
print("mem_read(0x20040024) =", int.from_bytes(cpu.mu.mem_read(0x20040024,4),'little'))
