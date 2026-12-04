
import sys, collections
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn import arm_const as A
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)
sites = collections.Counter()
first = {}
def hook(uc, access, address, size, value, user):
    if 0x40600800 <= address < 0x40600840 or address == 0x40308020:
        pc = uc.reg_read(A.UC_ARM_REG_PC)
        key = (pc, address)
        sites[key] += 1
        first.setdefault(key, cpu.ins)
cpu.mu.hook_add(unicorn.UC_HOOK_MEM_READ, hook)
st = cpu.run(entry=0x02000200, max_ins=6000000)
print("ins", st["instructions"], st["stop_reason"], "console:", repr(st["console"][:200]))
for (pc, addr), n in sites.most_common(12):
    print("  pc=%08X addr=%08X n=%d first_ins=%d" % (pc, addr, n, first[(pc, addr)]))
