
# -*- coding: utf-8 -*-
"""B-12：C-Core 的 SVC 分派表（0x0000377C 起）与「号<6」那条路 0x38F8。

实测向量表：Reset=0x02000000 Undef=0x3758 SVC=0x377C Prefetch=0x3764 Data=0x3770 IRQ=0x3640 FIQ=0x3754
SVC 处理：r1 = svc_imm24 ; subs r1,r1,#6 ; bmi 0x38F8 ; cmp r1,#0xA ; ldrls pc,[pc,r1,lsl#2] ; b 自旋
所以 6..0x10 走 0x37AC 处的跳转表，0..5 走 0x38F8。
"""
import sys, os
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
BASE = 0x02000000
here = os.path.dirname(os.path.abspath(__file__))
print("注意：0x0000xxxx 是 C-Core 运行期在 ITCM 里生成的代码，镜像里没有。")
print("      要读它必须先跑 C-Core 到装好向量那一步（_analysis/bC_vecs.py 已经证明它装了）。")
print()
print("=== 从 0x37A8 之前推：跳转表基址 ===")
print("  ldrls pc,[pc,r1,lsl#2] 位于 0x037A4，pc 读为 0x37A4+8 = 0x37AC，所以表在 0x37AC。")
print("  表项 n（n=0..0xA 对应 svc 6..0x10）地址 = 0x37AC + 4n")
print()
print("=== 需要从运行期读的地址清单 ===")
for n in range(0x0B):
    print("  svc 0x%02X -> 表项 @0x%04X" % (n + 6, 0x37AC + 4*n))
print()
print("=== 0x38F8 那条路（svc 0..5）===")
print("  同样要从运行期读：0x38F8 起 0x60 字节")
