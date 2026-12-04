
# -*- coding: utf-8 -*-
"""E-8：TCB+0x40 指向一个派发对象，它的 +8 就是"把任务挂进就绪队列"的回调。
把它读出来反汇编，就知道就绪队列在哪。"""
import sys, os, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
BASE = 0x02000000
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, "p0_image.bin"), "rb").read()
def rd32(a):
    o = a - BASE
    return struct.unpack_from("<I", data, o)[0] if 0 <= o <= len(data)-4 else None
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
for desc in (0x02153580,):
    print("=== 派发对象 0x%08X 前 8 字 ===" % desc)
    for k in range(8):
        print("  +0x%02X = 0x%08X" % (k*4, rd32(desc+4*k) or 0))
    fn = rd32(desc+8)
    print("  +0x08 = %s（就绪入队回调）" % (("0x%08X" % fn) if fn else None))
    print()
    if fn:
        print("=== 入队回调 0x%08X 反汇编 ===" % fn)
        raw = data[fn-BASE: fn-BASE+0x80]
        for i in md.disasm(raw, fn):
            extra = ""
            if "[pc," in i.op_str:
                try:
                    d = int(i.op_str.split("[pc,")[1].split("]")[0].strip().lstrip("#").rstrip("]"), 16)
                    if d >= 0x800: d -= 0x1000
                    va = i.address + 8 + d
                    extra = "   ; [%08X]=%08X" % (va, rd32(va) or 0)
                except Exception: pass
            print("  %08X  %-8s %s%s" % (i.address, i.mnemonic, i.op_str, extra))
