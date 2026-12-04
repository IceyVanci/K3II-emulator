# -*- coding: utf-8 -*-
"""A-1a 第 7 步：弄清记录 +4 指向的「存根」到底是什么。"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, ".")
import a1a_lib as L

print("=== 1. IRQ 0xB0 的记录 +4 = 0x022F453C 的完整函数 ===")
L.show(0x022F453C, 24)
print()
print("=== 2. IRQ 0x90 的记录 +4 = 0x022F413C ===")
L.show(0x022F413C, 20)
print()
print("=== 3. 密集 4 字节区 0x022F3500..0x022F3560 ===")
L.show(0x022F3500, 48)
print()
print("=== 4. 0x022F4120..0x022F4180（看 +4/0x20 交替） ===")
L.show(0x022F4120, 48)
print()
print("=== 5. 默认目标 0x025CD64C ===")
L.show(0x025CD64C, 20)
print()
print("=== 6. 存根里 bl 的公共函数 0x026EC4AC ===")
L.show(0x026EC4AC, 30)
print()
print("=== 7. 谁引用 0x409F2808 区域（ldr 字面量） ===")
for tgt in (0x409F2808, 0x40308118, 0x4030832C, 0x404A7A8C):
    rows = L.all_refs(tgt)
    print("  -- 0x%08X : %d 个引用点" % (tgt, len(rows)))
    for row in rows[:20]:
        print("     @0x%08X via %s r%d" % (row[0], row[1], row[2]))
