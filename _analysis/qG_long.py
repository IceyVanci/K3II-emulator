
import sys
sys.path.insert(0, ".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu

img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)
cpu.timer_enable = True
entry = []
gate = []
def on_code(uc, address, size, user):
    if address == 0x022E7B38:
        entry.append(cpu.ins)
    if address == 0x02544CB8:
        gate.append(cpu.ins)
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, on_code)
st = cpu.run(max_ins=300000000)
print("stop", st["stop_reason"], "ins", st["instructions"])
print("ticks", st["timer_ticks"], "taken", st["irq"]["taken"], "wfi", st["wfi"])
print("INIT entry executions:", entry)
print("gate calls:", len(gate), "last", gate[-5:] if gate else None)
def rd(a):
    try: return int.from_bytes(cpu.mu.mem_read(a, 4), "little")
    except Exception: return None
print("TCB +0x00=0x%08X +0x04=0x%08X +0x08=0x%08X +0x0C=0x%08X +0x3B byte=%s" % (
    rd(0x409F8008), rd(0x409F800C), rd(0x409F8010), rd(0x409F8014),
    int.from_bytes(cpu.mu.mem_read(0x409F8043,1),"little")))
print("per-cpu +0=0x%08X +4=0x%08X" % (rd(0x409F6820), rd(0x409F6824)))
print("console", repr(st["console"][:120]))
