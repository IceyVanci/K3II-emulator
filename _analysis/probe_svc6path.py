
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn import arm_const as A
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)
path = []
state = {"on": False, "done": False}
def h(uc, addr, size, user):
    if state["done"]:
        return
    if not state["on"]:
        if cpu.ins >= 713790:
            state["on"] = True
        else:
            return
    path.append(addr)
    if addr == 0x02544CBC or len(path) > 40000:
        state["done"] = True
        uc.emu_stop()
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, h)
st = cpu.run(max_ins=720000)
print("ins", st["instructions"], "path len", len(path))
uniq = []
seen = set()
for a in path:
    if a not in seen:
        seen.add(a); uniq.append(a)
print("unique PCs:", len(uniq))
print("first 60:", ["0x%08X"%a for a in uniq[:60]])
print("last 20:", ["0x%08X"%a for a in uniq[-20:]])
