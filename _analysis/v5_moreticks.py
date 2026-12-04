
# -*- coding: utf-8 -*-
"""V-5：既然 tick 累积会把任务从 dormant 推到 waiting，那就多给 10 倍 tick 看看会发生什么。

从复位、定时器开，跑到 ins≈10B（虚拟计数，WFI 快进），
观察：TCB 分布 / DPU 写次数 / 显示控制器写次数 / 控制台输出 / 停因。
"""
import sys, os, collections, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(here))
from unicorn import UC_HOOK_MEM_WRITE
from k3ii.engine.cpu import Cpu
IMG = os.path.join(here, "p0_image.bin")
data = open(IMG, "rb").read()
TB, ST = 0x409F8008, 0xF0

cpu = Cpu(data, mode="strict", with_devices=True)
cpu.timer_enable = True
cnt = {"dpu": 0, "disp": 0, "fb": 0, "lvds": 0}
def on_w(u, access, address, size, value, user):
    if 0x20800000 <= address < 0x20900000: cnt["dpu"] += 1
    elif 0x20000000 <= address < 0x20300000: cnt["disp"] += 1
    elif 0x20A00000 <= address < 0x20D00000: cnt["fb"] += 1
    elif 0x30018000 <= address < 0x30019000: cnt["lvds"] += 1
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
budget = 10_000_000_000
cpu._stop_reason = ""
cpu.run(entry=0x02000200, max_ins=budget)
print("跑到 ins=%d（stop=%s）" % (cpu.ins, cpu._stop_reason))
print("    ticks=%d 取中断=%d 实耗 %.1fs" % (cpu.timer_ticks, cpu.irqs_taken, time.time()-t0))
print("    TCB 分布=%s" % dist())
print("    控制台=%r（%d 字符）" % (uart(), len(uart())))
print("    写次数: DPU=%d 显示块=%d 帧缓冲=%d LVDS=%d" % (cnt["dpu"], cnt["disp"], cnt["fb"], cnt["lvds"]))
