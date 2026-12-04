
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn import arm_const as A
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)
path = []
state = {"on": False, "done": False}
def arm(uc, addr, size, user):
    if not state["on"]:
        state["on"] = True
def h(uc, addr, size, user):
    if state["done"] or not state["on"]:
        return
    if len(path) < 60000:
        path.append(addr)
    if addr == 0x02544CBC:
        state["done"] = True
        uc.emu_stop()
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, arm, begin=0x026EFCA0, end=0x026EFCA0)
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, h)
st = cpu.run(max_ins=760000)
print("ins", st["instructions"], "path len", len(path), "done", state["done"])
uniq = []
seen = set()
for a in path:
    if a not in seen:
        seen.add(a); uniq.append(a)
print("unique PCs:", len(uniq))
print("uniq:", ["0x%08X"%a for a in uniq[:80]])
