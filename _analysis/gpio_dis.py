
# -*- coding: utf-8 -*-
"""gpio_dis.py - 指定区间 ARM/Thumb 反汇编 + 字面量池解码。只读镜像。

用法: python gpio_dis.py 0x020289C0 0x02028B50 [arm|thumb] [名字]
"""
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM, CS_MODE_THUMB

IMG = "_analysis/p0_image.bin"; BASE = 0x02000000
data = open(IMG, "rb").read(); N = len(data)

def rd32(a):
    o = a - BASE
    if o < 0 or o + 4 > N: return None
    return int.from_bytes(data[o:o+4], "little")

def is_periph(v):
    return v is not None and (0x20000000 <= v <= 0x2FFFFFFF or 0x30000000 <= v <= 0x3FFFFFFF
                              or 0xD0000000 <= v <= 0xDFFFFFFF or 0xE0000000 <= v <= 0xFFFFFFFF
                              or 0xC0000000 <= v <= 0xCFFFFFFF)

def dump(a, b, mode="arm", label=""):
    m = CS_MODE_ARM if mode == "arm" else CS_MODE_THUMB
    md = Cs(CS_ARCH_ARM, m); md.detail = False
    lo = max(0, a - BASE); hi = min(N, b - BASE)
    print("\n########## %s  0x%08X..0x%08X (%s) ##########" % (label, a, b, mode.upper()))
    for ins in md.disasm(data[lo:hi], a):
        annot = ""
        if ins.mnemonic.startswith("ldr") and "pc" in ins.op_str:
            # 手工解析 [pc, #imm]
            s = ins.op_str
            try:
                imm = 0
                if "#" in s:
                    t = s.split("#")[1]
                    neg = t.startswith("-")
                    t = t.lstrip("-")
                    imm = int(t.split("]")[0].strip(), 0)
                    if neg: imm = -imm
                tgt = ((ins.address + 8 + imm) if m == CS_MODE_ARM else ((ins.address + 4) & ~3) + imm)
                v = rd32(tgt & ~3)
                if v is not None:
                    tag = "  <== 外设/特殊地址" if is_periph(v) else ""
                    annot = "      ; [0x%08X] = 0x%08X%s" % (tgt & ~3, v, tag)
            except Exception:
                pass
        print("  0x%08X  %-6s %-22s%s" % (ins.address, ins.mnemonic, ins.op_str, annot))

def words(a, n, label=""):
    print("\n--- words @0x%08X (%d) %s ---" % (a, n, label))
    for i in range(n):
        aa = a + 4*i; v = rd32(aa)
        extra = ""
        if v is not None and BASE <= v < BASE + N:
            extra += "  ->镜像中(内容 0x%08X)" % (rd32(v) or 0)
        if is_periph(v or 0): extra += "  <== 外设"
        print("   0x%08X: 0x%08X%s" % (aa, v if v is not None else 0, extra))

if __name__ == "__main__":
    job = sys.argv[1] if len(sys.argv) > 1 else "all"
    if job in ("all", "ctor"):
        dump(0x020289E0, 0x02028B34, "arm", "构造器邻域(0x02028B44 之前)")
        words(0x02028AFC, 16, "0x02028AFC 池")
        dump(0x02028B44, 0x02028BB8, "arm", "构造器 0x02028B44")
    if job in ("all", "gpio"):
        dump(0x0202C7E0, 0x0202C8D0, "arm", "GPIO 读写助手 0x0202C85C/74/88C")
        words(0x0202C8A0, 24, "0x0202C8A0 之后(池?)")
    if job in ("all", "tabB"):
        dump(0x022FE740, 0x022FE840, "arm", "第二张表 0x022FE7E8 邻域")
        words(0x022FE7D0, 14, "0x022FE7D0")
