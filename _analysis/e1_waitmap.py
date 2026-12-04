
# -*- coding: utf-8 -*-
"""E-1：86 个等待中的任务各自在等谁？这是屏幕/UI 的总闸门。"""
import sys, os, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(here))
from k3ii.engine import snapshot as S
IMG = os.path.join(here, "p0_image.bin"); SNAP = os.path.join(os.path.dirname(here), "_checkpoints", "boot.k3s")
cpu, _ = S.restore(open(IMG,"rb").read(), S.read(SNAP), mode="strict", with_devices=True)
uc = cpu.mu
r32 = lambda a: int.from_bytes(bytes(uc.mem_read(a,4)),"little")
r8  = lambda a: int.from_bytes(bytes(uc.mem_read(a,1)),"little")
TB, ST = 0x409F8008, 0xF0
OT, OS = 0x40A01808, 0x20
h2a = lambda h: OT + (h-1)*OS
a2h = lambda a: (a - OT)//OS + 1

rows = []
for s in range(96):
    t = TB + s*ST
    try:
        st = r8(t+0x3B); w = r32(t+0x4C); arg = r32(t+0x0C)
    except Exception:
        break
    main = None
    if arg:
        try:
            vt = r32(arg); main = r32(vt+8) if vt else None
        except Exception: pass
    rows.append((s, st, w, arg, main))
print("TCB 总数 %d；状态分布 %s" % (len(rows),
      dict(collections.Counter(r[1] for r in rows))))
print()
group = collections.defaultdict(list)
for s, st, w, arg, main in rows:
    if st == 2 and w:
        group[a2h(w)].append((s, main))
print("=== 等待中的任务按「等哪个句柄」分组（共 %d 组）===" % len(group))
for h in sorted(group):
    lst = group[h]
    obj = h2a(h)
    try:
        hdr = " ".join("%08X" % r32(obj+4*k) for k in range(6))
    except Exception:
        hdr = "--"
    print("  句柄 %3d @0x%08X  等它的任务 %d 个  slots=%s" %
          (h, obj, len(lst), [s for s, _ in lst][:8]))
    print("        对象头: %s" % hdr)
    for s, main in lst[:3]:
        print("        slot %2d main=%s" % (s, ("0x%08X" % main) if main else None))
print()
print("=== 只被 1 个任务等待的句柄（最容易逐个击破）===")
solo = [h for h in group if len(group[h]) == 1]
print("  共 %d 个: %s" % (len(solo), solo[:30]))
