# -*- coding: utf-8 -*-
"""X-19：读异常向量分发表，把 SVC 与 IRQ 的处理入口定出来。"""
import sys, os
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from k3ii.engine import snapshot as S
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
data = open(os.path.join(here, "p0_image.bin"), "rb").read()
BASE = 0x02000000
def rd(a, n=4):
    o = a - BASE
    return int.from_bytes(data[o:o+n], "little")
for lit in (0x022EC30C, 0x022EC310, 0x022EC314, 0x022EC318, 0x022EC31C, 0x022EC320, 0x022EC324):
    v = rd(lit)
    note = ""
    if BASE <= v < BASE + len(data): note = " -> 镜像内"
    elif 0x3F000000 <= v < 0x41000000: note = " -> SRAM"
    print("  字面量 0x%08X = 0x%08X%s" % (lit, v, note))
tab = rd(0x022EC314)
print()
print("分发表指针初值 0x%08X" % tab)
print("（运行期会被初始化，这里只能看初值；改从检查点读）")
cpu, _ = S.restore(data, S.read(os.path.join(root, "_checkpoints", "boot.k3s")),
                   mode="strict", with_devices=True)
mu = cpu.mu
def r32(a):
    try: return int.from_bytes(bytes(mu.mem_read(a, 4)), "little")
    except Exception: return -1
# 0x022EC2AC: ldr lr,[pc,#0x64] -> 0x022EC2B4+0x64 = 0x022EC318
for lit in (0x022EC318, 0x022EC31C, 0x022EC320, 0x022EC324):
    print("  运行期 [0x%08X] = 0x%08X" % (lit, r32(lit)))
t = r32(0x022EC318)
if t > 0:
    for i in range(0, 8):
        v = r32(t + i*4)
        print("    表[%d] = 0x%08X%s" % (i, v, "  <- 镜像内" if BASE <= v < BASE+len(data) else ""))
    # 若表里存的是二级指针
    print()
    print("  二级：")
    for i in range(0, 4):
        v = r32(t + i*4)
        if 0x3F000000 <= v < 0x41000000:
            print("    表[%d] -> [0x%08X] = 0x%08X" % (i, v, r32(v)))
