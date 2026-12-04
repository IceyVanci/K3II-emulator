# -*- coding: utf-8 -*-
"""T-4b：修正上一版的下标 bug，把「谁写等待对象 +0x1C」的 PC 打出来。"""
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
cpu = Cpu(img, mode="strict", with_devices=True); cpu.timer_enable = True
hits = collections.Counter(); first = {}
def on_w(u, access, address, size, value, user):
    obj = (address & ~3) - 0x1C
    if obj in targets:
        pc = u.reg_read(UC_ARM_REG_PC)
        hits[pc] += 1
        first.setdefault(pc, (cpu.ins, cpu.timer_ticks, obj, targets[obj], value & 0xFFFFFFFF))
cpu.mu.hook_add(UC_HOOK_MEM_WRITE, on_w)
cpu._stop_reason = ""
cpu.run(entry=0x02000200, max_ins=1_150_000_000)
print("等待对象 %d 个；它们的 +0x1C 被写 %d 次，来自 %d 个 PC" % (len(targets), sum(hits.values()), len(hits)))
for pc, n in hits.most_common(12):
    ins, t, obj, slot, v = first[pc]
    print("   pc=0x%08X  %5d 次  首次 ins=%d t=%d 对象0x%08X(槽%d) 值=0x%08X" % (pc, n, ins, t, obj, slot, v))
