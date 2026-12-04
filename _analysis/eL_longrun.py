
# -*- coding: utf-8 -*-
"""E-16：长跑 —— 按住 S2、每 20 万条一个 tick 并送一次按键中断，跑 2000 万条，
看任务状态分布 / DPU 写 / 显示控制器写 会不会在某个时刻变化。

目的：把「叫不醒」这个结论从「跑了 10M 没变」加强到「跑了 20M 也没变」，
或者反过来捉到一个迟到的唤醒。
"""
import sys, os, collections, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(here))
from unicorn import UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_PC
from k3ii.engine import snapshot as S
from k3ii.host.keypad import KeyPad

IMG = os.path.join(here, "p0_image.bin"); SNAP = os.path.join(os.path.dirname(here), "_checkpoints", "boot.k3s")
TB, ST = 0x409F8008, 0xF0
PERIOD = 200_000
TOTAL = 20_000_000
cpu, _ = S.restore(open(IMG,"rb").read(), S.read(SNAP), mode="strict", with_devices=True)
uc = cpu.mu
pad = KeyPad(cpu)
pad.set_level(0xD0002054, 0x02, 0)          # 按住 S2
cpu.timer_enable = False
cpu.irq_period = PERIOD
cpu.irq_number = cpu.timer_irq
cpu.irq_start = cpu.ins
r8 = lambda a: int.from_bytes(bytes(uc.mem_read(a,1)),"little")
def dist():
    c = collections.Counter()
    for s in range(96):
        try: c[r8(TB+s*ST+0x3B)] += 1
        except Exception: break
    return dict(c)
counts = {"dpu": 0, "disp": 0, "fb": 0}
def on_w(u, access, address, size, value, user):
    if 0x20800000 <= address < 0x20900000: counts["dpu"] += 1
    elif 0x20000000 <= address < 0x20100000: counts["disp"] += 1
    elif 0x20A00000 <= address < 0x20B00000: counts["fb"] += 1
uc.hook_add(UC_HOOK_MEM_WRITE, on_w)
base = cpu.ins
t0 = time.time()
print("开始: ins=%d 状态 %s" % (base, dist()), flush=True)
rnd = 0
while cpu.ins - base < TOTAL:
    rnd += 1
    target = ((cpu.ins // PERIOD) + 1) * PERIOD + 2
    cpu._stop_reason = ""
    cpu.run(entry=uc.reg_read(UC_ARM_REG_PC), max_ins=target)
    cpu._stop_reason = ""
    cpu.irqs_raised += 1
    cpu._ic_pending(0xB0)
    cpu.run(entry=uc.reg_read(UC_ARM_REG_PC), max_ins=cpu.ins + 30_000)
    if rnd % 10 == 0:
        print("  轮%3d ins=%-10d 状态 %s 取中断=%d DPU=%d 显示=%d 帧=%d %.0fs"
              % (rnd, cpu.ins, dist(), cpu.irqs_taken, counts["dpu"], counts["disp"],
                 counts["fb"], time.time()-t0), flush=True)
print()
print("结束: ins=%d (%d 轮) 状态 %s" % (cpu.ins, rnd, dist()))
print("     取走中断=%d DPU写=%d 显示控制器写=%d 帧缓冲写=%d"
      % (cpu.irqs_taken, counts["dpu"], counts["disp"], counts["fb"]))
print("     停因=%s 控制台=%r" % (cpu._stop_reason, (cpu.console if hasattr(cpu,"console") else "")))
