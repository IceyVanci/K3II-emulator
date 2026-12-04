
# -*- coding: utf-8 -*-
"""E-10：就绪位图在哪、槽 77 的位有没有被置上、谁在扫它。"""
import sys, os, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(here))
from k3ii.engine import snapshot as S
from k3ii.host.probe import GuestCall

IMG = os.path.join(here, "p0_image.bin"); SNAP = os.path.join(os.path.dirname(here), "_checkpoints", "boot.k3s")
data = open(IMG, "rb").read()
BASE = 0x02000000
def rd32i(a):
    o = a - BASE
    return struct.unpack_from("<I", data, o)[0] if 0 <= o <= len(data)-4 else None

print("=== 对 0x40308E1C 做静态 xref（镜像里出现这个常量的地方）===")
n = 0
for off in range(0, len(data)-4, 4):
    if struct.unpack_from("<I", data, off)[0] == 0x40308E1C:
        print("  镜像 0x%08X" % (off + BASE)); n += 1
print("  共 %d 处" % n)
print()

cpu, _ = S.restore(data, S.read(SNAP), mode="strict", with_devices=True)
uc = cpu.mu
r32 = lambda a: int.from_bytes(bytes(uc.mem_read(a,4)),"little")
r8  = lambda a: int.from_bytes(bytes(uc.mem_read(a,1)),"little")
TB, ST = 0x409F8008, 0xF0
print("=== 运行期 ===")
print("  [0x40308E1C] = 0x%08X" % r32(0x40308E1C))
ptr = r32(0x40308E1C)
if ptr:
    ws = [r32(ptr + 4*i) for i in range(8)]
    print("  位图 0x%08X 前 8 字: %s" % (ptr, " ".join("%08X" % w for w in ws)))
    def bit(slot):
        w = ws[slot >> 5] if (slot >> 5) < len(ws) else 0
        return (w >> (slot & 31)) & 1
    print("  槽 77 的位 = %d ; 0..7 各槽: %s" % (bit(77), [bit(i) for i in range(8)]))
    print("  置位槽（前 20 个）: %s" % [s for s in range(96) if bit(s)][:20])
print()
# 唤醒之后再读一次
gc = GuestCall(cpu)
T = TB + 77*ST
cpu._stop_reason = ""
gc.call(0x0213F068, [T, 0xFFCE0000], 300_000, restore_sp=0x409F7FF8)
ws2 = [r32(ptr + 4*i) for i in range(8)] if ptr else []
if ptr:
    def bit2(slot):
        w = ws2[slot >> 5] if (slot >> 5) < len(ws2) else 0
        return (w >> (slot & 31)) & 1
    print("  唤醒后位图: %s" % " ".join("%08X" % w for w in ws2))
    print("  唤醒后槽77 位 = %d ; 槽77 状态 = %d" % (bit2(77), r8(T+0x3B)))
    print("  唤醒后置位槽: %s" % [s for s in range(96) if bit2(s)][:20])
