# -*- coding: utf-8 -*-
"""A-1a 第 10 步：反汇编「写者」——分配表基址 / 填表 / 建向量表 的代码。"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, ".")
import a1a_lib as L

for name, addr, n in [
    ("A. 分配并写入表基址的函数（ins=113386, pc=0x0212B900 写 [0x40308118]=0x409F2808）", 0x0212B860, 60),
    ("B. 主填表循环（pc=0x0212BD64）", 0x0212BCC0, 56),
    ("C. 次填表（pc=0x0212E91C）", 0x0212E8C0, 40),
    ("D. 另一填表（pc=0x02134E74）", 0x02134E20, 40),
    ("E. 建向量表 + 写 vec[0]（pc=0x021207C0 / 0x0212080C）", 0x02120780, 56),
    ("F. memset（pc=0x02712D1C）", 0x02712CE0, 40),
]:
    print("=== %s ===" % name)
    L.show(addr, n)
    print()

print("=== G. 读者回顾：0x02151C00 附近（公共 IRQ 处理读 [0x40308118]） ===")
L.show(0x02151BF0, 12)
print()
print("=== H. 0x02127F1C 附近（C 分派器用记录 +4，缺省回落表头 +4） ===")
L.show(0x02127F00, 32)
