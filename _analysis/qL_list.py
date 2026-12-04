
import sys, collections
sys.path.insert(0, ".")
import unicorn
from unicorn import UC_MEM_READ, UC_MEM_WRITE, UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu

img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)
cpu.timer_enable = True
HEAD = 0x403081F0
NODE = 0x409F8070
acc = collections.Counter()
firstlast = {}
def on_mem(uc, access, address, size, value, user):
    if HEAD <= address < HEAD + 8 or NODE <= address < NODE + 8:
        key = (address, "R" if access == UC_MEM_READ else "W")
        acc[key] += 1
        f = firstlast.get(key)
        if f is None:
            firstlast[key] = [cpu.ins, cpu.ins]
        else:
            f[1] = cpu.ins
cpu.mu.hook_add(UC_HOOK_MEM_READ | UC_HOOK_MEM_WRITE, on_mem)
st = cpu.run(max_ins=20000000)
print("stop", st["stop_reason"], "ins", st["instructions"], "ticks", st["timer_ticks"])
print("accesses to the wait-list head 0x%08X and node 0x%08X:" % (HEAD, NODE))
for k in sorted(acc):
    print("   0x%08X %s  count=%-6d first=%-9d last=%d" % (k[0], k[1], acc[k],
          firstlast[k][0], firstlast[k][1]))
def rd(a):
    return int.from_bytes(cpu.mu.mem_read(a, 4), "little")
print("head now: 0x%08X 0x%08X ; node: 0x%08X 0x%08X" % (rd(HEAD), rd(HEAD+4), rd(NODE), rd(NODE+4)))
