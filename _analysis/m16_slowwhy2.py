
# -*- coding: utf-8 -*-
"""m16_slowwhy2 —— 推进后，连叶子函数是否也「跑满预算」？"""
import os, sys, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
os.chdir(ROOT); sys.path.insert(0, ROOT)
import profiles
from k3ii.host.fwtext import FirmwareText

DIV=0x02712C44     # x / n 的小叶子函数（此前验证过）
def probe(machine, tag, fn, r0=100, r1=7):
    ft=FirmwareText(machine, stride=384, size=0x80000)
    i0=machine.ins; t=time.time()
    ret=ft._call(fn, r0=r0, r1=r1, limit=200_000)
    print("%-20s 用时 %.3fs 执行 %d 条 ret=%r" % (tag, time.time()-t, machine.ins-i0, ret))

cpu,_=profiles.build("P-resume")
probe(cpu, "boot 后 叶子", DIV)
probe(cpu, "boot 后 叶子2", DIV)
cpu._stop_reason=""
cpu.resume(cpu.ins + 25_000)
print("（推进 25,000 条后 ticks=%d）" % cpu.timer_ticks)
probe(cpu, "推进后 叶子", DIV)
probe(cpu, "推进后 叶子2", DIV)
