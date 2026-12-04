# -*- coding: utf-8 -*-
"""T-4：86 个等待任务的「事件位图」(+0x1C) 在整场启动里有没有被任何代码写过？
   如果一次都没有，那就可以下结论：运行时里没有任何路径能唤醒它们。
"""
import sys, os, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_PC
from k3ii.engine import snapshot as S
from k3ii.engine.cpu import Cpu
img = open(os.path.join(here, "p0_image.bin"), "rb").read()
boot, _ = S.restore(img, S.read(os.path.join(root, "_checkpoints", "boot.k3s")),
                    mode="strict", with_devices=True)
TB, ST = 0x409F8008, 0xF0
targets = {}
for slot in range(96):
    t = TB + slot * ST
    try:
        if bytes(boot.mu.mem_read(t + 0x3B, 1))[0] != 2: continue
        obj = int.from_bytes(bytes(boot.mu.mem_read(t + 0x4C, 4)), "little")
    except Exception:
        continue
    if 0x40000000 <= obj < 0x40C00000:
        targets[obj] = slot
print("等待对象 %d 个（去重后）" % len(targets))
cpu = Cpu(img, mode="strict", with_devices=True); cpu.timer_enable = True
hits = collections.Counter()
def on_w(u, access, address, size, value, user):
    o = address & ~3
    if (o - 0x1C) in targets:
        hits[(o, u.reg_read(UC_ARM_REG_PC))] += 1
cpu.mu.hook_add(UC_HOOK_MEM_WRITE, on_w)
cpu._stop_reason = ""
cpu.run(entry=0x02000200, max_ins=1_150_000_000)
print("A9 ins=%d ticks=%d" % (cpu.ins, cpu.timer_ticks))
print("这些对象的 +0x1C 被写 %d 次" % sum(hits.values()))
for (o, pc), n in hits.most_common(10):
    print("   对象 0x%08X (槽 %d)  +0x1C 被写 %d 次  pc=0x%08X" % (o, targets[o], n, pc))
if not hits: print("   >>> 一次都没有：运行时里没有路径能唤醒这 %d 个任务" % len(targets))
