
"""后台长程跑：跑到指定计数指令，定期打印进度（给 job_output 收集）。"""
import sys, time, json
sys.path.insert(0, ".")
import unicorn
from k3ii.engine.cpu import Cpu

target = int(sys.argv[1]) if len(sys.argv) > 1 else 6_000_000_000
every = int(sys.argv[2]) if len(sys.argv) > 2 else 500_000_000

img = open("_analysis/p0_image.bin", "rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)
cpu.timer_enable = True

marks = []
def on_code(uc, addr, size, user):
    if cpu.ins // every > len(marks):
        marks.append((cpu.ins, cpu.timer_ticks, cpu.wfi_count, addr, cpu.irqs_taken))
        print("  ins=%-12d ticks=%-7d wfi=%-7d taken=%-6d pc=0x%08X" % marks[-1], flush=True)

cpu.mu.hook_add(unicorn.UC_HOOK_CODE, on_code)
t0 = time.time()
st = cpu.run(max_ins=target)
el = time.time() - t0

def rd(a):
    try: return int.from_bytes(cpu.mu.mem_read(a, 4), "little")
    except Exception: return None
uart = ""
for d in cpu.router.devices:
    if hasattr(d, "get_text"): uart = d.get_text()
print()
print("elapsed   %.1fs" % el)
print("ins       %d" % st["instructions"])
print("stop      %s" % st["stop_reason"])
print("ticks     %d  taken=%d  wfi=%d" % (st["timer_ticks"], st["irq"]["taken"], st["wfi"]))
print("console   %d chars %r" % (len(uart), uart[:120]))
print("journal   %d" % st["journal"])
print("INIT      state=0x%02X" % int.from_bytes(cpu.mu.mem_read(0x409F8008+0x3B,1),"little"))
print("per-cpu   cur=0x%08X ready=0x%08X" % (rd(0x409F6820) or 0, rd(0x409F6824) or 0))
if cpu.journal.records:
    r = cpu.journal.records[-1]
    print("last      ins=%d pc=0x%08X %s addr=0x%08X %s %s" % (
        r.ins, r.pc, r.kind, r.addr, r.region, r.reason))
