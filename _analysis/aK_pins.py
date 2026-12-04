
import sys, collections
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
c = Cpu(img, mode="strict", with_devices=True)
c.timer_enable = True
c.run(max_ins=1_140_000_000)
regs = [0xD0002100 + n*4 for n in range(0, 32)]
print("reg         reads  writes(logged)")
for a in regs:
    r = c.router.reads.get(a, 0)
    w = sum(1 for (pc, addr, v, s) in c.router.log if addr == a)
    if r or w:
        print("0x%08X  %-6d %d" % (a, r, w))
print()
# 也看 0xD0002000 一族
print("0xD00020xx:")
for a in [0xD0002000 + n*4 for n in range(0, 24)]:
    r = c.router.reads.get(a, 0)
    w = sum(1 for (pc, addr, v, s) in c.router.log if addr == a)
    if r or w:
        print("0x%08X  %-6d %d" % (a, r, w))
