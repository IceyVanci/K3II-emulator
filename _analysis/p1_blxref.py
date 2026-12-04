
# -*- coding: utf-8 -*-
"""P-1：用 BL/BLX 编码反查调用点（比字面量扫描更能找到"谁调了它"）。

BL  编码：cond 1011 imm24，目标 = 当前地址 + 8 + sign_extend(imm24 << 2)
BLX 编码：cond 1111 101H imm24，目标 = 当前地址 + 8 + (H<<1) + sign_extend(imm24<<2)，并切 Thumb
"""
import sys, os, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, "p0_image.bin"), "rb").read()
BASE = 0x02000000
TARGETS = {0x0213D20C: "疑似上下文切换", 0x0213F138: "TCB+0x70 的派发函数",
           0x02151A30: "空闲循环", 0x0213F068: "内核 make-ready",
           0x0213CEAC: "唤醒里的集合操作", 0x021365E0: "唤醒处理"}
hits = {t: [] for t in TARGETS}
n = len(data) - 8
for off in range(0, n, 4):
    w = struct.unpack_from("<I", data, off)[0]
    if (w >> 28) == 0xF:
        continue
    top = (w >> 24) & 0xF
    if top == 0xB:                      # BL
        imm = w & 0xFFFFFF
        if imm & 0x800000: imm -= 0x1000000
        pc = BASE + off
        tgt = (pc + 8 + (imm << 2)) & 0xFFFFFFFF
        if tgt in hits and len(hits[tgt]) < 12:
            hits[tgt].append(("BL", pc))
for t, name in TARGETS.items():
    lst = hits[t]
    print("=== 0x%08X（%s）被 BL 调用 %d 处%s ==="
          % (t, name, len(lst), "" if len(lst) < 12 else "（已截断）"))
    for kind, pc in lst:
        print("    %s @ 0x%08X" % (kind, pc))
    print()
