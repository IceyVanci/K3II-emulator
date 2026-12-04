
import sys, struct, collections
sys.path.insert(0, ".")
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
for v in (0xC6000000, 0xC7000000):
    pat = struct.pack("<I", v)
    i=-1; slots=[]
    while True:
        i = img.find(pat, i+1)
        if i<0: break
        slots.append(BASE+i)
    print("%08X literal slots=%d first=%s" % (v, len(slots), ["%08X"%s for s in slots[:6]]))

# 运行期：记录谁在读写 0xC600/0xC700
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn import arm_const as A
cpu = Cpu(img, mode="discovery", with_devices=True)
pcs = collections.Counter()
def h(uc, access, address, size, value, user):
    if 0xC6000000 <= address < 0xC8000000:
        pcs[(uc.reg_read(A.UC_ARM_REG_PC), address & 0xFFFFF000)] += 1
cpu.mu.hook_add(unicorn.UC_HOOK_MEM_WRITE, h)
cpu.mu.hook_add(unicorn.UC_HOOK_MEM_READ, h)
st = cpu.run(max_ins=4000000)
print("ins=%d stop=%s" % (st["instructions"], st["stop_reason"]))
for (pc, page), n in pcs.most_common(10):
    print("   pc=%08X page=%08X  n=%d" % (pc, page, n))
