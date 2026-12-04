# -*- coding: utf-8 -*-
"""X-2：从检查点直接读出 86 个 waiting 任务的「等待对象」到底是什么。

不跑，纯读内存：
  TCB+0x4C 等待对象指针、TCB+0x80 等待掩码、TCB+0x50 返回码槽、TCB+0x0C 参数、[arg]+8 任务体入口
然后按等待对象分组，每组打印对象控制块前 0x40 字节，并判断它落在哪张表里。
"""
import sys, os, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(here))
from k3ii.engine import snapshot as S

IMG = os.path.join(here, "p0_image.bin")
SNAP = os.path.join(os.path.dirname(here), "_checkpoints", "boot.k3s")
TB, ST, NSLOT = 0x409F8008, 0xF0, 96
OB, OS = 0x40A01808, 0x20

cpu, _ = S.restore(open(IMG, "rb").read(), S.read(SNAP), mode="strict", with_devices=True)
mu = cpu.mu
def r8(a):  return int.from_bytes(bytes(mu.mem_read(a, 1)), "little")
def r16(a): return int.from_bytes(bytes(mu.mem_read(a, 2)), "little")
def r32(a):
    try: return int.from_bytes(bytes(mu.mem_read(a, 4)), "little")
    except Exception: return -1

rows = []
for s in range(NSLOT):
    t = TB + s * ST
    try: st = r8(t + 0x3B)
    except Exception: break
    if st == 0: continue
    rows.append(dict(slot=s, st=st, arg=r32(t + 0x0C), wait=r32(t + 0x4C),
                     mask=r32(t + 0x80), ret=r32(t + 0x50), prio=r32(t + 0x80),
                     sp=r32(t + 0xE0), pc=r32(t + 0xDC)))
print("非空 TCB %d 个，状态分布 %s" % (len(rows), dict(sorted(collections.Counter(r["st"] for r in rows).items()))))

def body(arg):
    if not arg or arg == 0xFFFFFFFF: return None
    vt = r32(arg)
    return r32(vt + 8) if vt not in (-1, 0) else None

def classify(p):
    if p == -1 or p == 0: return "空"
    for name, base, span in (("TCB表", TB, NSLOT * ST), ("内核对象表", OB, 0x2000),
                             ("镜像", 0x02000000, 0x01010000), ("SRAM", 0x3F000000, 0x02000000),
                             ("DDR", 0x40000000, 0x08000000), ("外设", 0xD0000000, 0x30000000)):
        pass
    lo, hi = sorted((p, p))
    if TB <= p < TB + NSLOT * ST: return "TCB表内"
    if OB <= p < OB + 0x2000: return "内核对象表内"
    if 0x02000000 <= p < 0x03000000: return "镜像内"
    if 0x3F000000 <= p < 0x41000000: return "SRAM内"
    if 0x40000000 <= p < 0x48000000: return "DDR内"
    if 0x30000000 <= p < 0x40000000: return "IO内"
    return "0x%08X" % p

print()
print("== 96 槽明细（含任务体入口）==")
for r in rows:
    b = body(r["arg"])
    print("  槽%2d st=0x%02X arg=0x%08X body=%-10s wait=0x%08X(%s) mask=0x%08X ret=0x%08X sp=0x%08X"
          % (r["slot"], r["st"], r["arg"], ("0x%08X" % b) if b else "None",
             r["wait"] & 0xFFFFFFFF, classify(r["wait"]), r["mask"], r["ret"], r["sp"]))

print()
print("== 按等待对象分组 ==")
g = collections.defaultdict(list)
for r in rows:
    if r["st"] == 2:
        g[r["wait"] & 0xFFFFFFFF].append(r["slot"])
for w, slots in sorted(g.items(), key=lambda kv: -len(kv[1])):
    print("  wait=0x%08X (%s) 任务 %d 个: %s" % (w, classify(w), len(slots), slots[:12]))
    hdr = " ".join("%08X" % (r32(w + i * 4) & 0xFFFFFFFF) for i in range(12))
    print("      对象前 48 字节: %s" % hdr)

print()
print("== 等待掩码/返回槽去重 ==")
print("  掩码:", dict(collections.Counter(r["mask"] for r in rows if r["st"] == 2)))
print("  返回槽前 5:", [hex(r["ret"] & 0xFFFFFFFF) for r in rows if r["st"] == 2][:5])
