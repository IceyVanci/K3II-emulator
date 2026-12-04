
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn import arm_const as A
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)
marks = []
next_at = [25000]
def hook(uc, addr, size, user):
    if cpu.ins >= next_at[0]:
        next_at[0] += 25000
        try:
            ptr = int.from_bytes(bytes(uc.mem_read(0x404A7A8C,4)),"little")
            v20 = int.from_bytes(bytes(uc.mem_read(ptr+0x20*4,4)),"little") if ptr else -1
            v2f = int.from_bytes(bytes(uc.mem_read(ptr+0x2F*4,4)),"little") if ptr else -1
        except Exception:
            ptr, v20, v2f = -1, -1, -1
        marks.append((cpu.ins, ptr, v20, v2f))
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, hook)
st = cpu.run(max_ins=720000)
print("ins", st["instructions"], st["stop_reason"])
for m in marks:
    print("  ins=%-7d table=%s [0x20]=%s [0x2F]=%s" % (
        m[0], "0x%08X"%m[1] if m[1]>0 else str(m[1]),
        "0x%08X"%m[2] if m[2]>0 else str(m[2]),
        "0x%08X"%m[3] if m[3]>0 else str(m[3])))
