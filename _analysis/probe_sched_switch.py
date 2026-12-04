
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn import arm_const as A
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="discovery", with_devices=True)
cpu.timer_enable = True
cpu.timer_irq = 27
ev = []
def h(uc, addr, size, user):
    if len(ev) < 40:
        try:
            cur = int.from_bytes(bytes(uc.mem_read(0x409F6820, 4)), "little")
            rdy = int.from_bytes(bytes(uc.mem_read(0x409F6824, 4)), "little")
        except Exception:
            cur = rdy = -1
        ev.append((cpu.ins, addr, cur, rdy))
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, h, begin=0x02151A18, end=0x02151A18)
st = cpu.run(max_ins=3000000)
print("ins=%d stop=%s ticks=%d taken=%d console=%d" % (
    st["instructions"], st["stop_reason"], st["timer_ticks"], st["irq"]["taken"], st["console_chars"]))
print("idle-loop entries (ins, pc, current_task, ready_count):")
for e in ev[:20]:
    print("   ins=%-8d pc=%08X cur=%08X ready=%08X" % e)
