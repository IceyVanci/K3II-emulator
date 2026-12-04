
# -*- coding: utf-8 -*-
"""B-21：mode 0 全量折叠 —— 把 AF / S2 / S1 一起做出来。

0x0209C720(obj, 0) 会：poll 矩阵 -> byte0..2；读 13 个 GPIO -> byte5/6/7；
拨轮增量 -> byte8/9；DPU -> byte3。这里只关心 byte5，看 AF/S2/S1 三位对不对。
byte5 的位序（实测）：bit0=0xA0(AF) bit1=0xA1(S2) bit4=0x42(S1) bit5=0x8F bit6=0x90 bit7=0x91
"""
import sys, os
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(here))
from k3ii.engine import snapshot as S
from k3ii.engine.secondcore import SecondCore

IMG = os.path.join(here, "p0_image.bin"); SNAP = os.path.join(os.path.dirname(here), "_checkpoints", "boot.k3s")
host, _ = S.restore(open(IMG,"rb").read(), S.read(SNAP), mode="strict", with_devices=True)
core = SecondCore(host)
core.reset()
core.watch_call(0x0209BDE4)     # CMatrixSwitchService
core.watch_call(0x0209C210)     # CSwitchService init
core.attach_switch_matrix([0x15, 0x22, 0x90])
for _ in range(200):
    if core.captured(0x0209BDE4) and core.captured(0x0209C210):
        break
    if core.run(10_000)["reason"] != "count":
        break
mtx = core.captured(0x0209BDE4); sw = core.captured(0x0209C210)
print("CMatrixSwitchService = %s  CSwitchService = %s" % (mtx, sw))
if not (mtx and sw):
    print("没构造出来，退出"); sys.exit(0)
u32 = core.u32
st = u32(sw + 0x80)
print("状态缓冲 = 0x%08X" % (st or 0))
uc = core.uc
def setbits(addr, mask, on):
    v = u32(addr) or 0
    v = (v | mask) if on else (v & ~mask & 0xFFFFFFFF)
    uc.mem_write(addr, v.to_bytes(4, "little"))
cases = [
    ("全不按",           (0, 0, 0)),
    ("只 AF",            (1, 0, 0)),
    ("只 S2",            (0, 1, 0)),
    ("只 S1",            (0, 0, 1)),
    ("AF+S2+S1",         (1, 1, 1)),
]
for name, (af, s2, s1) in cases:
    setbits(0xD0002054, 0x01, af)
    setbits(0xD0002054, 0x02, s2)
    setbits(0xD000200C, 0x10, s1)
    core.call(0x0209C720, [sw, 0], limit=800_000)
    b5 = core.u8(st + 5) if st else None
    b0 = core.u8(st + 0) if st else None
    print("  %-10s status[5]=%s  bit0(AF)=%s bit1(S2)=%s bit4(S1)=%s  byte0=%s"
          % (name,
             ("0x%02X" % b5) if b5 is not None else "--",
             ((b5 >> 0) & 1) if b5 is not None else "-",
             ((b5 >> 1) & 1) if b5 is not None else "-",
             ((b5 >> 4) & 1) if b5 is not None else "-",
             ("0x%02X" % b0) if b0 is not None else "--"))
