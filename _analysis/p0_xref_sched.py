
# -*- coding: utf-8 -*-
"""P-0：为下一阶段方案做静态取证 —— 对「调度相关」的几个函数地址做 xref。

找的是这四个地址在镜像里作为**字面量**出现的位置（= 被当作函数指针/常量使用）：
    0x0213D20C  疑似上下文切换（内含 VFP 保存，字面量表里有 0x40308E1C）
    0x0213F138  每个 TCB 的 +0x70 存的就是它（唤醒/派发）
    0x02151A30  空闲循环 PC（1 亿条长跑时恒定停在这里）
    0x0213CEAC  唤醒处理里调用的那个（0x40308E1C, TCB）
"""
import sys, os, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, "p0_image.bin"), "rb").read()
BASE = 0x02000000
TARGETS = [0x0213D20C, 0x0213F138, 0x02151A30, 0x0213CEAC, 0x40308E1C, 0x0213F068]
for tgt in TARGETS:
    pat = struct.pack("<I", tgt)
    offs, i = [], data.find(pat)
    while i != -1 and len(offs) < 60:
        offs.append(i); i = data.find(pat, i + 1)
    print("=== 0x%08X 作为字面量出现 %d 处 ===" % (tgt, len(offs)))
    for o in offs[:12]:
        print("    镜像地址 0x%08X" % (o + BASE))
    if len(offs) > 12:
        print("    ...（其余略）")
    print()
