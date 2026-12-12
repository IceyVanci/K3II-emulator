# -*- coding: utf-8 -*-
"""R04 静态第 14 步（最后一问）：0x02707650 / 0x027DB54C / 0x027DB554 这三个 getter 到底返回什么。
若 0x02707650 返回的是「界面像素缓冲指针」，那它的 30 个调用者也需要逐个定性；
若它只返回宽度/尺寸之类，则绘制入口仍然只有 draw_string 一条。
只读镜像。
"""
import sys, os, struct

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
IMG = os.path.join(HERE, "p0_image.bin")
BASE = 0x02000000
data = open(IMG, "rb").read()

from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)


def dis(start, n, label):
    print("")
    print("  --- %s @0x%08X ---" % (label, start))
    off = start - BASE
    for ins in md.disasm(data[off:off + n * 4], start):
        print("    %08X  %-8s %s" % (ins.address, ins.mnemonic, ins.op_str))


dis(0x02707650, 14, "0x02707650")
dis(0x027DB54C, 10, "0x027DB54C")
dis(0x027DB554, 10, "0x027DB554")
# 一个调用者：0x024B11A4 的上下文（它 BL 到 0x02707650）
print("")
print("=== 调用者样例 0x024B1140..0x024B11D0 ===")
off = 0x024B1140 - BASE
for ins in md.disasm(data[off:off + 0x90], 0x024B1140):
    print("    %08X  %-8s %s" % (ins.address, ins.mnemonic, ins.op_str))
