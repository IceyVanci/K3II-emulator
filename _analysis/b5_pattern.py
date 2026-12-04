
# -*- coding: utf-8 -*-
"""资源 id 编号规律：id -> (数据寄存器, 掩码)。

实测数据来自 B-5：让 C-Core 跑到资源登记阶段，读 0x40006944 得到 18 项：
  id 0x026..0x02D -> 0xD0002000 mask 0x01..0x80
  id 0x02E..0x035 -> 0xD0002004 mask 0x01..0x80
  id 0x036..0x037 -> 0xD0002008 mask 0x01,0x02
规律：【推断·强】id = 0x26 + port*8 + bit  <=>  (0xD0002000 + 4*port, 1<<bit)
18 项全部吻合，故用它预测按键那 4 个还没有实测到的 id。
"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

BASE_ID, BASE_ADDR = 0x26, 0xD0002000
def predict(rid):
    n = rid - BASE_ID
    if n < 0:
        return None
    port, bit = n >> 3, n & 7
    return (BASE_ADDR + 4*port, 1 << bit)

MEASURED = {}
for i in range(8):
    MEASURED[0x26 + i] = (0xD0002000, 1 << i)
    MEASURED[0x2E + i] = (0xD0002004, 1 << i)
MEASURED[0x36] = (0xD0002008, 0x01)
MEASURED[0x37] = (0xD0002008, 0x02)

print("=== 用规律复算已实测的 %d 项 ===" % len(MEASURED))
bad = 0
for rid, (a, m) in sorted(MEASURED.items()):
    pa, pm = predict(rid)
    ok = (pa == a and pm == m)
    if not ok:
        bad += 1
        print("  id 0x%03X 实测 (%08X,0x%02X) 预测 (%08X,0x%02X)  <- 不一致" % (rid, a, m, pa, pm))
print("  不一致 %d 项 / %d" % (bad, len(MEASURED)))
print()
print("=== 按键相关的 id 预测 ===")
NAMES = {0x31: "矩阵组0 选通", 0x32: "矩阵组1 选通", 0x33: "矩阵组2 选通",
         0x42: "S1 半按", 0x91: "byte5.bit7 (mode2)", 0xA0: "AF 按钮", 0xA1: "S2 全按",
         0x8F: "byte5.bit5", 0x90: "byte5.bit6", 0x138: "矩阵读电平对象"}
for rid in (0x31, 0x32, 0x33, 0x42, 0x8F, 0x90, 0x91, 0xA0, 0xA1, 0x138):
    p = predict(rid)
    tag = "实测" if rid in MEASURED else "推断"
    if p:
        print("  id 0x%03X %-16s -> 地址 0x%08X 掩码 0x%02X  [%s]"
              % (rid, NAMES.get(rid, ""), p[0], p[1], tag))
    else:
        print("  id 0x%03X %-16s -> 超出线性区间，不能用规律推  [未知]" % (rid, NAMES.get(rid, "")))
print()
print("=== 顺带确认：矩阵三组选通 mask 与 id 0x31/32/33 一致（实测 0x031/0x032/0x033 行）===")
for rid in (0x31, 0x32, 0x33):
    a, m = predict(rid)
    print("  id 0x%03X -> 0x%08X mask 0x%02X" % (rid, a, m))
