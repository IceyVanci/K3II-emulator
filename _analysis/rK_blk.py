
import sys, collections
sys.path.insert(0, ".")
import unicorn
from unicorn import UC_MEM_READ, UC_MEM_WRITE, UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
c = Cpu(img, mode="strict", with_devices=True)
c.timer_enable = True
R = collections.Counter(); W = collections.Counter(); V = collections.defaultdict(collections.Counter)
def on_r(uc, access, address, size, value, user):
    if 0x30013000 <= address < 0x30013040:
        R[address - 0x30013000] += 1
        try: V[address & 0xFFF][int.from_bytes(uc.mem_read(address, size), "little")] += 1
        except Exception: pass
def on_w(uc, access, address, size, value, user):
    if 0x30013000 <= address < 0x30013040:
        W[address - 0x30013000] += 1
        V[address & 0xFFF][("W", value)] += 1
c.mu.hook_add(UC_HOOK_MEM_READ | UC_HOOK_MEM_WRITE, on_r if False else on_r, None)
c.mu.hook_add(UC_HOOK_MEM_WRITE, on_w)
s = c.run(max_ins=20000000)
print("ins=%d console=%d" % (s["instructions"], s["console_chars"]))
print("reads by offset:", [(hex(k), v) for k, v in sorted(R.items())])
print("writes by offset:", [(hex(k), v) for k, v in sorted(W.items())])
for k in sorted(V):
    print("   0x%03X values: %s" % (k, V[k].most_common(4)))
