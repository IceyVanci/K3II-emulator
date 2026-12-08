
# -*- coding: utf-8 -*-
"""m16_slowwhy —— 为什么 run() 之后脱离上下文的调用慢 8 倍：量「执行了多少条 / 是否回到返桩」。"""
import os, sys, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
os.chdir(ROOT); sys.path.insert(0, ROOT)
import profiles
from k3ii.host.fwtext import FirmwareText, WHITE

def probe(machine, tag):
    ft=FirmwareText(machine, stride=384, size=0x80000)
    ins0=machine.ins
    t=time.time()
    buf=ft.draw("SHARPNESS", 0, 0, lines=1, color=WHITE)
    dt=time.time()-t
    stats=FirmwareText.stats(buf)
    print("%-22s 用时 %.3fs，执行 %d 条，非零像素 %d" % (tag, dt, machine.ins-ins0, stats["nonzero"]))
    return dt

cpu,_=profiles.build("P-resume")
probe(cpu, "boot 后第一次")
probe(cpu, "boot 后第二次")
cpu._stop_reason=""
cpu.resume(cpu.ins + 25_000)
print("（已推进 25,000 条，ticks=%d）" % cpu.timer_ticks)
probe(cpu, "推进之后")
probe(cpu, "再画一次")
