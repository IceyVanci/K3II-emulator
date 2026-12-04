# -*- coding: utf-8 -*-
"""T-2：看看槽 69（唯一未知的活跃任务）与槽 16/82（从未初始化完）的 TCB 到底是啥。"""
import sys, os
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from k3ii.engine import snapshot as S
ROOT = root
img = open(os.path.join(here, "p0_image.bin"), "rb").read()
snap = S.read(os.path.join(ROOT, "_checkpoints", "boot.k3s"))
cpu, _ = S.restore(img, snap, mode="strict", with_devices=True)
mu = cpu.mu
TB, ST = 0x409F8008, 0xF0
def u32(a): return int.from_bytes(bytes(mu.mem_read(a, 4)), "little")
def u8(a): return bytes(mu.mem_read(a, 1))[0]
for slot in (0, 18, 19, 69, 73, 16, 82, 1, 65, 66, 67):
    t = TB + slot * ST
    st = u8(t + 0x3B)
    print("槽 %2d  tcb=0x%08X" % (slot, t))
    print("      +0x0C arg=0x%08X  +0x3A prio=%d  +0x3B state=%d  +0x3C wmode=%d"
          % (u32(t+0x0C), u8(t+0x3A), st, u8(t+0x3C)))
    print("      +0x40 disp=0x%08X  +0x4C wait=0x%08X  +0x50 rc=0x%08X"
          % (u32(t+0x40), u32(t+0x4C), u32(t+0x50)))
    print("      +0x54 mask=0x%08X  +0x58 mode=0x%08X  +0x5C wb=0x%08X  +0x70 fn=0x%08X"
          % (u32(t+0x54), u32(t+0x58), u32(t+0x5C), u32(t+0x70)))
    print("      +0xB4 to=0x%08X  +0xB8 acc=0x%08X  +0xE0 sp=0x%08X"
          % (u32(t+0xB4), u32(t+0xB8), u32(t+0xE0)))
    arg = u32(t + 0x0C)
    if 0x40000000 <= arg < 0x40C00000:
        body = u32(arg + 8)
        print("      任务体（[[arg]+8]）= 0x%08X" % body)
