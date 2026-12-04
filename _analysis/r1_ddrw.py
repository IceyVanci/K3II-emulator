
import sys, collections
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu

img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)
cpu.timer_enable = True
dev = None
for d in cpu.router.devices:
    if d.base == 0x20040000:
        dev = d; break
# 记录对 0x20040000 的所有写（通过 Router.log）
import unicorn
from unicorn import UC_HOOK_MEM_WRITE
wr = []
def on_w(uc, access, address, size, value, user):
    if 0x20040000 <= address < 0x20040100:
        wr.append((cpu.ins, address - 0x20040000, value, uc.reg_read(15)))
cpu.mu.hook_add(UC_HOOK_MEM_WRITE, on_w)
st = cpu.run(max_ins=6000000)
print("ins", st["instructions"], "console", repr(st["console"][:60]))
print("writes to 0x200400xx:", len(wr))
for w in wr[:25]:
    print("   ins=%-9d +0x%02X <- 0x%08X pc=0x%08X" % w)
print()
print("current dev.mem words with nonzero:")
for o in range(0, 0x100, 4):
    v = dev.word(o)
    if v:
        print("   +0x%02X = 0x%08X" % (o, v))
print("read of 0x20040024 via uc:", int.from_bytes(cpu.mu.mem_read(0x20040024,4),'little'))
