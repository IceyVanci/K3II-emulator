
"""后台：跑到 6e9，然后回溯 INIT 的栈，回答「稳态时它停在哪里」。"""
import sys, time
sys.path.insert(0, ".")
import unicorn
from k3ii.engine.cpu import Cpu

BASE = 0x02000000
img = open("_analysis/p0_image.bin", "rb").read()
N = len(img)
blset = {}
for off in range(0, N - 4, 4):
    w = int.from_bytes(img[off:off+4], "little")
    op = w & 0x0F000000
    if op not in (0x0B000000, 0x0A000000):
        continue
    d = w & 0xFFFFFF
    if d & 0x800000:
        d -= 0x1000000
    a = BASE + off
    blset[a] = ((a + 8) + d * 4) & 0xFFFFFFFF
print("blset", len(blset), flush=True)

cpu = Cpu(img, mode="strict", with_devices=True)
cpu.timer_enable = True
t0 = time.time()
st = cpu.run(max_ins=6_000_000_000)
print("elapsed %.1fs ins=%d stop=%s ticks=%d wfi=%d" % (
    time.time() - t0, st["instructions"], st["stop_reason"],
    st["timer_ticks"], st["wfi"]), flush=True)

def rd(a):
    try:
        return int.from_bytes(cpu.mu.mem_read(a, 4), "little")
    except Exception:
        return None

A = 0x409F8008
print("INIT state=0x%02X +0x08=0x%08X +0x68=0x%08X +0x70=0x%08X +0x50=0x%08X" % (
    int.from_bytes(cpu.mu.mem_read(A + 0x3B, 1), "little"),
    rd(A + 0x08) or 0, rd(A + 0x68) or 0, rd(A + 0x70) or 0, rd(A + 0x50) or 0), flush=True)
B = 0x409F80F8
print("EMTsk state=0x%02X +0x68=0x%08X" % (
    int.from_bytes(cpu.mu.mem_read(B + 0x3B, 1), "little"), rd(B + 0x68) or 0), flush=True)

sp = rd(A + 0x50)
print("INIT stack unwind (sp=0x%08X):" % (sp or 0), flush=True)
if sp:
    n = 0
    for k in range(0, 0x1200, 4):
        v = rd(sp + k)
        if v is None:
            break
        if (v - 4) in blset:
            print("   [sp+0x%04X] ret 0x%08X <- 0x%08X -> 0x%08X" % (
                k, v, v - 4, blset[v - 4]), flush=True)
            n += 1
            if n > 24:
                break
    print("frames:", n, flush=True)
