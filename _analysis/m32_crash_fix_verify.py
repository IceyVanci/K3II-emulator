#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""m32: 验证 E49 崩溃修复 —— 会话关闭时的工作线程/Uc 释放竞争。

A 组（修复后的正规路径）：session.run() 分片推进 + close(1.0) 后正常退出。
   预期：8/8 exit 0（修复前同形会因为 join 超时、解释器退出时释放仍在 emu_start 的 Uc 而 0xC0000005）。
B 组（对照，仍走旧的"直接往队列塞长任务"路径，绕过分片）：close(0.001) 后退出。
   预期：仍会崩 —— 证明危险确实存在，A 组的干净是修复带来的，不是环境变了。
"""
import pathlib
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = pathlib.Path(__file__).resolve().parent.parent
PY = sys.executable

CHILD_A = r'''
import pathlib, sys, threading, time
ROOT = pathlib.Path(r"%s")
sys.path.insert(0, str(ROOT))
from k3ii.ui.session import EmulatorSession, load_cold_machine
cpu = load_cold_machine(max_ins=300000)
s = EmulatorSession(machine_factory=lambda: cpu)
s.start(); s.boot("cold")
t = threading.Thread(target=lambda: s.run(10 ** 8), name="hot")
t.start()
time.sleep(0.3)
s.close(timeout=1.0)
print("A: flag=%%s alive=%%s" %% (s.thread_alive_after_close, s._thread.is_alive()), flush=True)
''' % str(ROOT)

CHILD_B = r'''
import pathlib, sys, threading, time
ROOT = pathlib.Path(r"%s")
sys.path.insert(0, str(ROOT))
from k3ii.ui.session import EmulatorSession, load_cold_machine
cpu = load_cold_machine(max_ins=300000)
s = EmulatorSession(machine_factory=lambda: cpu)
s.start(); s.boot("cold")
box = {"done": threading.Event(), "result": None, "error": None}
def hot():
    cpu._stop_reason = ""
    return cpu.run(entry=cpu.reset_entry, max_ins=100_000_000)
s._q.put((hot, (), {}, box))
time.sleep(0.3)
s.close(timeout=0.001)
print("B: after close alive=%%s" %% (s._thread.is_alive(),), flush=True)
''' % str(ROOT)


def run_child(tag, code, n):
    codes = []
    for i in range(n):
        p = subprocess.run([PY, "-c", code], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=300)
        rc = p.returncode
        codes.append(rc)
        print("  %s[%d] rc=%s%s" % (tag, i, rc,
                                    "" if rc == 0 else "  <-- 非 0"), flush=True)
    return codes


print("=== E49 修复验证（%s）===" % sys.version.split()[0], flush=True)
a = run_child("A", CHILD_A, 8)
b = run_child("B", CHILD_B, 4)
print()
print("A 组（正规 API）：%d/%d 干净退出" % (sum(1 for c in a if c == 0), len(a)), flush=True)
print("B 组（绕过分片的对照）：%d/%d 干净退出" % (sum(1 for c in b if c == 0), len(b)), flush=True)
print("结论：%s" % ("A 全干净 ⇒ 修复有效；B 仍崩 ⇒ 危险机制可复现" if all(c == 0 for c in a) and any(c != 0 for c in b) else "需要再看"), flush=True)
sys.exit(0 if all(c == 0 for c in a) else 1)