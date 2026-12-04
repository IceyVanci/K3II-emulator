
# -*- coding: utf-8 -*-
"""V-3：关键判据 —— 87 个 dormant 的任务，到底是「从未创建」还是「创建了没启动」？

看 TCB+0x0C（参数指针）与 [arg]+8（任务体入口）：
  两者都空 -> 从未创建
  有入口   -> 创建了，只是没被启动
对照：无定时器轮廓下 86 个 waiting 任务的同两项。
"""
import sys, os, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(here))
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
IMG = os.path.join(here, "p0_image.bin"); SNAP = os.path.join(os.path.dirname(here), "_checkpoints", "boot.k3s")
data = open(IMG, "rb").read()
TB, ST = 0x409F8008, 0xF0

def survey(cpu, label):
    r8  = lambda a: int.from_bytes(bytes(cpu.mu.mem_read(a,1)),"little")
    r32 = lambda a: int.from_bytes(bytes(cpu.mu.mem_read(a,4)),"little")
    rows = []
    for s in range(96):
        t = TB + s*ST
        try:
            st = r8(t+0x3B); arg = r32(t+0x0C)
        except Exception:
            break
        main = None
        if arg:
            try:
                vt = r32(arg); main = r32(vt+8) if vt else None
            except Exception: pass
        rows.append((s, st, arg, main))
    dist = collections.Counter(r[1] for r in rows)
    print("== %s ==" % label)
    print("   状态分布 %s" % dict(dist))
    for want, name in ((8, "dormant"), (2, "waiting")):
        sub = [r for r in rows if r[1] == want]
        if not sub: continue
        with_main = [r for r in sub if r[3]]
        with_arg  = [r for r in sub if r[2]]
        print("   %-8s %3d 个：有参数 %3d，有任务体入口 %3d" %
              (name, len(sub), len(with_arg), len(with_main)))
        for s, st, arg, main in sub[:5]:
            print("      槽 %2d arg=0x%08X main=%s" % (s, arg, ("0x%08X" % main) if main else None))
    print()

print("== A. 无定时器（严格基线配置）==")
cpu = Cpu(data, mode="strict", with_devices=True)
cpu._stop_reason = ""
cpu.run(entry=0x02000200, max_ins=4_000_000)
survey(cpu, "无定时器 @%d 条（stop=%s）" % (cpu.ins, cpu._stop_reason))

print("== B. 定时器开、irq29 ==")
cpu = Cpu(data, mode="strict", with_devices=True)
cpu.timer_enable = True
cpu._stop_reason = ""
cpu.run(entry=0x02000200, max_ins=8_000_000)
survey(cpu, "定时器开 @%d 条（stop=%s, ticks=%d）" % (cpu.ins, cpu._stop_reason, cpu.timer_ticks))
