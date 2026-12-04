
# -*- coding: utf-8 -*-
"""gpio_fields.py - 描述符 setter/getter 精确字段映射 + 构造点全貌。只读镜像。"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM

IMG = "_analysis/p0_image.bin"; BASE = 0x02000000
data = open(IMG, "rb").read(); N = len(data)
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)

def rd32(a):
    o = a - BASE
    return int.from_bytes(data[o:o+4], "little") if 0 <= o <= N-4 else None

def dis(a, b, label):
    print("\n########## %s  0x%08X..0x%08X ##########" % (label, a, b))
    lo = max(0, a-BASE); hi = min(N, b-BASE)
    for ins in md.disasm(data[lo:hi], a):
        print("  0x%08X  %-6s %-20s" % (ins.address, ins.mnemonic, ins.op_str))

def func_at(a, maxlen=0x120, label=""):
    """从 a 反汇编到遇到 pop{...pc} / bx lr / b (tail) 为止"""
    print("\n--- 函数 %s @0x%08X ---" % (label, a))
    lo = a - BASE
    n = 0
    for ins in md.disasm(data[lo:lo+maxlen], a):
        print("  0x%08X  %-6s %-20s" % (ins.address, ins.mnemonic, ins.op_str))
        n += 1
        if ins.mnemonic in ("pop", "bx") and "pc" in ins.op_str or ins.mnemonic == "bx":
            break
        if ins.mnemonic == "b" and ins.op_str.startswith("#") and n > 2:
            print("   (tail 分支，停)")
            break

if __name__ == "__main__":
    job = sys.argv[1] if len(sys.argv) > 1 else "setters"
    if job == "setters":
        # 描述符 setter 群（0x020b892x..0x020b897x）
        dis(0x020B8920, 0x020B8988, "描述符 setter 群")
    elif job == "getters":
        dis(0x020B9DA0, 0x020B9E00, "对象 getter 群")
    elif job == "ctor":
        dis(0x02028B44, 0x02028BE0, "构造器完整")
    elif job == "build":
        dis(0x02028880, 0x020289E8, "描述符构建函数（前半）")
    elif job == "callers":
        # BL 目标统计
        pass
