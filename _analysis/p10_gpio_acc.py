
import sys, collections
sys.path.insert(0, ".")
import unicorn
from unicorn import UC_MEM_READ, UC_MEM_WRITE, UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE
from k3ii.engine.cpu import Cpu

img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)

reads = collections.Counter()
writes = collections.Counter()
def on_mem(uc, access, address, size, value, user):
    if not (0xD0002000 <= address < 0xD0003000):
        return
    off = address - 0xD0002000
    if access == UC_MEM_READ:
        reads[off] += 1
    else:
        writes[off] += 1
cpu.mu.hook_add(UC_HOOK_MEM_READ | UC_HOOK_MEM_WRITE, on_mem)

st = cpu.run(max_ins=4000000)
print("stop", st["stop_reason"], "ins", st["instructions"])
allo = sorted(set(reads) | set(writes))
for off in allo:
    print("   +0x%03X   r=%-6d w=%-6d" % (off, reads[off], writes[off]))
print("total reads %d (%d offsets), writes %d (%d offsets)" % (
    sum(reads.values()), len(reads), sum(writes.values()), len(writes)))
