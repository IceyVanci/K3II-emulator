
import sys
sys.path.insert(0, ".")
import unicorn
from k3ii.engine.cpu import Cpu

img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)
cpu.timer_enable = True
cpu.timer_irq = 29
marks = []
def on_code(uc, a, s, u):
    if cpu.ins in (10000000, 50000000, 100000000, 200000000):
        marks.append((cpu.ins, uc.reg_read(5)))
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, on_code)
st = cpu.run(max_ins=300000000)
def rd(a):
    try: return int.from_bytes(cpu.mu.mem_read(a, 4), "little")
    except Exception: return None
print("irq29 300M: stop=%s ins=%d ticks=%d taken=%d wfi=%d console=%d journal=%d" % (
    st["stop_reason"], st["instructions"], st["timer_ticks"], st["irq"]["taken"],
    st["wfi"], st["console_chars"], st["journal"]))
print("console:", repr(st["console"][:300]))
print("kernel time:", rd(0x403081E0))
print("hot reads:", st["hot_reads"])
print("device writes:", st["device_writes"], "exc:", st["exceptions"]["counts"])
