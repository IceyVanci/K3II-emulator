
# -*- coding: utf-8 -*-
"""W-1：给 tick 一路加到 100 万次量级，看 86 个"等待"里有没有任何一个被自然唤醒。

轮廓：复位 + timer_enable=True + timer_irq=29，跑到 ins=1e10（虚拟计数，WFI 快进）。
每 1e9 打印一次分布/DPU 写/控制台，输出同时写盘便于后台轮询。
"""
import sys, os, collections, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(here))
from unicorn import UC_HOOK_MEM_WRITE
from k3ii.engine.cpu import Cpu

class _NullJournal:
    def __init__(self): self.records = []
    def add(self, **kw): return None
    def write_jsonl(self, path): pass

IMG = os.path.join(here, "p0_image.bin")
data = open(IMG, "rb").read()
TB, ST = 0x409F8008, 0xF0
OUT = os.path.join(here, "w1_ticks.txt")
log = open(OUT, "w", encoding="utf-8")
def emit(s):
    print(s, flush=True); log.write(s + "\n"); log.flush()

cpu = Cpu(data, mode="strict", with_devices=True)
cpu.journal = _NullJournal()
cpu.timer_enable = True
cnt = {"dpu": 0, "disp": 0, "fb": 0}
def on_w(u, access, address, size, value, user):
    if 0x20800000 <= address < 0x20900000: cnt["dpu"] += 1
    elif 0x20000000 <= address < 0x20300000: cnt["disp"] += 1
    elif 0x20A00000 <= address < 0x20D00000: cnt["fb"] += 1
cpu.mu.hook_add(UC_HOOK_MEM_WRITE, on_w)
def uart():
    for d in cpu.router.devices:
        if hasattr(d, "get_text"): return d.get_text()
    return ""
def dist():
    c = collections.Counter()
    for s in range(96):
        c[int.from_bytes(bytes(cpu.mu.mem_read(TB+s*ST+0x3B,1)),"little")] += 1
    return dict(sorted(c.items()))

t0 = time.time()
RESET = 0x02000200
emit("开始：复位 + timer on + IRQ29，目标 ins=1e10")
done = 0
while done < 10_000_000_000:
    prev = done; done += 1_000_000_000
    cpu._stop_reason = ""
    entry = RESET if prev == 0 else cpu.mu.reg_read(15)
    cpu.run(entry=entry, max_ins=done)
    emit("  ins=%-13d ticks=%-7d 取中断=%-7d 分布=%s DPU=%d 控制台=%d 字符 %.0fs"
         % (cpu.ins, cpu.timer_ticks, cpu.irqs_taken, dist(), cnt["dpu"], len(uart()), time.time()-t0))
    if cpu._stop_reason != "max-instructions":
        emit("  提前停止: %s" % cpu._stop_reason); break
emit("最终: ins=%d ticks=%d 控制台=%r DPU=%d 显示块=%d 帧=%d"
     % (cpu.ins, cpu.timer_ticks, uart(), cnt["dpu"], cnt["disp"], cnt["fb"]))
log.close()
