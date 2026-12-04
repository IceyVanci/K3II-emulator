
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
import unicorn
from unicorn import arm_const as A
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def dis(start, n):
    out=[]
    for i in md.disasm(img[start-BASE: start-BASE+n*4], start):
        out.append("  %08X  %-8s %-8s %s" % (i.address, i.bytes.hex(), i.mnemonic, i.op_str))
        if len(out)>=n: break
    return "\n".join(out)

cpu = Cpu(img, mode="strict", with_devices=True)
path=[]; state={"on":False,"done":False}
def arm(uc,a,s,u):
    state["on"]=True
def h(uc,a,s,u):
    if state["done"] or not state["on"]: return
    path.append(a)
    if a == 0x02544CBC:
        state["done"]=True; uc.emu_stop()
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, arm, begin=0x026EFCA0, end=0x026EFCA0)
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, h)
cpu.run(max_ins=760000)
uniq=[]; seen=set()
for a in path:
    if a not in seen: seen.add(a); uniq.append(a)
print("uniq[80:]:", ["0x%08X"%a for a in uniq[80:]])
print("last 24 path:", ["0x%08X"%a for a in path[-24:]])
print()
print("=== syscall entry 0x02151EC0 ===")
print(dis(0x02151EC0, 22))
print()
print("=== 0x0212E91C ===")
print(dis(0x0212E91C, 24))
