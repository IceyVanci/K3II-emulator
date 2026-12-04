
# -*- coding: utf-8 -*-
"""B-1'：A9 已经映射的 0x00000000-0x00003FFF 里到底是什么？
如果里面有异常向量表，C-Core 的 SVC 就有落点。"""
import sys, os
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(here))
from k3ii.engine import snapshot as S
IMG = os.path.join(here, "p0_image.bin")
CK = os.path.join(os.path.dirname(here), "_checkpoints", "boot.k3s")
c, _ = S.restore(open(IMG, "rb").read(), S.read(CK), mode="strict", with_devices=True)
uc = c.mu
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)

raw = bytes(uc.mem_read(0x00000000, 0x40))
print("0x00000000 前 64 字节:", raw.hex(" "))
print()
print("=== 作为 ARM 指令看（异常向量只有前 0x20 是可能的本体）===")
for a in range(0x00, 0x20, 4):
    w = int.from_bytes(raw[a:a+4], "little")
    ins = list(md.disasm(raw[a:a+4], a))
    print("  %02X: %08X  %s" % (a, w, (ins[0].mnemonic + " " + ins[0].op_str) if ins else "?"))
print()
nz = 0
base = 0x00000000
for off in range(0, 0x4000, 4):
    if int.from_bytes(bytes(uc.mem_read(base+off, 4)), "little") != 0:
        nz += 1
print("0x00000000-0x00003FFF 非零字: %d / %d" % (nz, 0x4000//4))
# 找第一个非零区
first = None
for off in range(0, 0x4000, 4):
    if int.from_bytes(bytes(uc.mem_read(base+off, 4)), "little") != 0:
        first = base+off; break
print("首个非零字地址: %s" % (("0x%08X" % first) if first is not None else "无"))
if first is not None:
    lo = first & ~0xF
    print("  附近:", bytes(uc.mem_read(lo, 32)).hex(" "))
