
import sys
sys.path.insert(0, ".")
import unicorn
from unicorn import UC_MEM_WRITE, UC_HOOK_MEM_WRITE
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu

img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)

def rd(a):
    try: return int.from_bytes(cpu.mu.mem_read(a, 4), "little")
    except Exception: return None

FLAG = 0x4030811C
writes = []
def on_write(uc, access, address, size, value, user):
    if abs(address - FLAG) < 4:
        writes.append((cpu.ins, address, value, uc.reg_read(UC_ARM_REG_PC)))
cpu.mu.hook_add(UC_HOOK_MEM_WRITE, on_write)

sample = []
def on_code(uc, address, size, user):
    if cpu.ins in (1000000, 2000000, 3000000, 3500000):
        sample.append((cpu.ins, address))
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, on_code)

st = cpu.run(max_ins=4000000)
print("stop", st["stop_reason"], "ins", st["instructions"])
print("flag 0x%08X value at end = %s" % (FLAG, rd(FLAG)))
print("writes to flag:", len(writes))
for w in writes[:20]:
    print("   ins=%-9d addr=0x%08X val=0x%08X pc=0x%08X" % w)
print()
print("fp register / per-cpu block:")
for a in (0x409F6820, 0x40308118, 0x4030811C, 0x40308120):
    print("   [0x%08X] = %s" % (a, rd(a)))
