
import sys
sys.path.insert(0, ".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu

img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)
cpu.timer_enable = True
cpu.timer_irq = 29
entry = []
def on_code(uc, address, size, user):
    if address == 0x022E7B38:
        entry.append(cpu.ins)
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, on_code)
st = cpu.run(max_ins=20000000)
def rd(a):
    try: return int.from_bytes(cpu.mu.mem_read(a, 4), "little")
    except Exception: return None
print("irq29: stop=%s ins=%d ticks=%d taken=%d wfi=%d" % (
    st["stop_reason"], st["instructions"], st["timer_ticks"], st["irq"]["taken"], st["wfi"]))
print("console:", repr(st["console"][:200]))
print("exc:", st["exceptions"]["counts"])
print("INIT entry executions:", entry)
print("kernel time [0x403081E0]=0x%08X [0x403081E4]=0x%08X" % (rd(0x403081E0), rd(0x403081E4)))
print("per-cpu cur=%s ready=%s" % (rd(0x409F6820), rd(0x409F6824)))
print("INIT TCB state byte +0x3B =", int.from_bytes(cpu.mu.mem_read(0x409F8043,1),"little"))
print("INIT TCB next/prev = 0x%08X 0x%08X" % (rd(0x409F8008), rd(0x409F800C)))
