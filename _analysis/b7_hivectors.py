
# -*- coding: utf-8 -*-
"""B-7：C-Core 的异常向量到底在低端 0x0 还是高端 0xFFFF0000？

ARM926EJ-S 的向量基址由 cp15 c1 的 V 位决定；镜像里有 70 处 0xFFFF0000 字面量，
而 A9 的映射表里确实有 0xFFFF0000-0xFFFFFFFF 这一块。先看一眼里面是什么。
"""
import sys, os
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(here))
from k3ii.engine import snapshot as S
IMG = os.path.join(here, "p0_image.bin"); SNAP = os.path.join(os.path.dirname(here), "_checkpoints", "boot.k3s")
cpu, _ = S.restore(open(IMG,"rb").read(), S.read(SNAP), mode="strict", with_devices=True)
uc = cpu.mu
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
for base in (0xFFFF0000, 0x00000000):
    print("=== 0x%08X 前 0x28 字节 ===" % base)
    try:
        raw = bytes(uc.mem_read(base, 0x28))
    except Exception as e:
        print("  读不到: %r" % (e,)); print(); continue
    print("  hex:", raw.hex(" "))
    for off in range(0, 0x20, 4):
        w = int.from_bytes(raw[off:off+4], "little")
        ins = list(md.disasm(raw[off:off+4], base+off))
        print("    +%02X %08X  %s" % (off, w, (ins[0].mnemonic+" "+ins[0].op_str) if ins else "?"))
    # 如果是 ldr pc,[pc,#imm] 形式，把目标字也打出来
    print()
