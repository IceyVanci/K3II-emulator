# -*- coding: utf-8 -*-
"""X-7：86 个阻塞任务「卡在哪个调用上」——读保存的栈，找回地址。

同时把三个显示相关任务（槽65/66/67）的等待对象完整解出来。
"""
import sys, os, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from k3ii.engine import snapshot as S

IMG = os.path.join(here, "p0_image.bin"); SNAP = os.path.join(root, "_checkpoints", "boot.k3s")
TB, ST, NSLOT = 0x409F8008, 0xF0, 96
OB = 0x40A01808
cpu, _ = S.restore(open(IMG, "rb").read(), S.read(SNAP), mode="strict", with_devices=True)
mu = cpu.mu
def r8(a):  return int.from_bytes(bytes(mu.mem_read(a, 1)), "little")
def r32(a):
    try: return int.from_bytes(bytes(mu.mem_read(a, 4)), "little")
    except Exception: return -1
def ok(a):  return 0x02000000 <= a < 0x03000000

rows = []
for s in range(NSLOT):
    t = TB + s*ST
    try: st = r8(t+0x3B)
    except Exception: break
    if st == 0: continue
    rows.append((s, st, t))

print("== 每个阻塞任务的保存栈顶（只标出像镜像地址的字）==")
for s, st, t in rows:
    if st != 2: continue
    sp = r32(t+0xE0)
    wait = r32(t+0x4C)
    words = [r32(sp + i*4) for i in range(0, 16)] if 0x40000000 <= sp < 0x48000000 or 0x7EA00000 <= sp < 0x7EB00000 else []
    marks = " ".join("@%02d:0x%08X" % (i, w) for i, w in enumerate(words) if ok(w))
    print("  槽%2d sp=0x%08X wait=0x%08X(%d)  %s" % (s, sp, wait, (wait-OB)//0x20+1 if OB <= wait < OB+0x4000 else -1, marks))

print()
print("== 三个显示相关任务的等待对象全解 ==")
for s in (65, 66, 67, 74, 83):
    t = TB + s*ST
    st = r8(t+0x3B)
    if st != 2: continue
    w = r32(t+0x4C)
    print("  槽%d 等待对象 0x%08X  id=%d" % (s, w, (w-OB)//0x20+1 if OB <= w < OB+0x4000 else -1))
    for i in range(0, 16):
        v = r32(w + i*4)
        note = ""
        if TB <= v < TB + NSLOT*ST: note = " -> TCB 槽%d" % ((v-TB)//ST)
        elif OB <= v < OB+0x4000: note = " -> 对象 id=%d" % ((v-OB)//0x20+1)
        elif ok(v): note = " -> 代码"
        print("      +0x%02X = 0x%08X%s" % (i*4, v, note))

print()
print("== 等待对象 id 直方图（86 个阻塞任务）==")
h = collections.Counter()
for s, st, t in rows:
    if st != 2: continue
    w = r32(t+0x4C)
    h[(w-OB)//0x20+1 if OB <= w < OB+0x4000 else -1] += 1
print("  ", dict(sorted(h.items())))
print()
print("== 等待对象中「等待链头」指向的 TCB 与任务体 ==")
def body(a):
    v = r32(a + 0x0C)
    if not v: return None
    return r32(r32(v) + 8)
for s, st, t in rows:
    if st != 2: continue
    w = r32(t+0x4C)
    if OB <= w < OB+0x4000:
        oid = (w-OB)//0x20+1
        print("  对象 id=%-4d obj=0x%08X  +0=0x%08X +8=0x%08X +0x10=0x%08X +0x1C=0x%08X"
              % (oid, w, r32(w), r32(w+8), r32(w+0x10), r32(w+0x1C)))
