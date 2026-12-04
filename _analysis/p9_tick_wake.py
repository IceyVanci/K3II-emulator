
import sys
sys.path.insert(0, ".")
from unicorn.arm_const import UC_ARM_REG_PC
from k3ii.engine.cpu import Cpu

img = open("_analysis/p0_image.bin", "rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)
cpu.timer_enable = True
cpu.timer_irq = 27

CB = 0x409F6820
seen = []
last = None
samples = []
hit_idle_after = []
wake_after_idle = []

def rd(addr):
    try:
        return int.from_bytes(cpu.mu.mem_read(addr, 4), "little")
    except Exception:
        return -1

orig_run = cpu.run

# 采样钩子：每 20000 条指令看一次调度器每 CPU 块
import unicorn
def on_code(uc, address, size, user):
    if cpu.ins % 20000 == 0:
        cur = rd(CB)
        rdy = rd(CB + 4)
        samples.append((cpu.ins, cur, rdy))
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, on_code)

# 跟踪：空闲之后 tick 进中断时，中断处理程序返回后队列是否非空
def on_irq_entry():
    pass

st = cpu.run(max_ins=20000000)
print("STOP", st["stop_reason"], "ins", st["instructions"])
print("ticks", st["timer_ticks"], "taken", st["irq"]["taken"], "wfi", st["wfi"])
print("console", repr(st["console"][:100]))

# 只看 3.5M 之后的采样
after = [(i, c, r) for (i, c, r) in samples if i > 3500000]
print("samples after 3.5M:", len(after))
uniq = {}
for i, c, r in after:
    uniq.setdefault((c, r), []).append(i)
print("distinct (cur,ready) after 3.5M:")
for k, v in sorted(uniq.items(), key=lambda kv: -len(kv[1]))[:12]:
    print("   cur=0x%08X ready=0x%08X  n=%d  first=%d last=%d" % (k[0], k[1], len(v), v[0], v[-1]))

# 中断次数在 3.5M 之后的分布 —— 看 tick 是否真的还在进
print("exc counts", st["exceptions"]["counts"])
