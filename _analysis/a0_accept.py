
# -*- coding: utf-8 -*-
"""A-0 验收探针：按组位图 + GPIO 电平 -> 真实折叠代码 -> 状态位。"""
import sys, os
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(here))
from k3ii.engine import snapshot as S
from k3ii.host.keypad import (KeyPad, GPIO_DEFAULT, BIT_S1, BIT_91, STATUS)

IMG = os.path.join(here, "p0_image.bin")
CK = os.path.join(os.path.dirname(here), "_checkpoints", "boot.k3s")
c, _ = S.restore(open(IMG, "rb").read(), S.read(CK), mode="strict", with_devices=True)
pad = KeyPad(c)

print("=== 1. 按组位图（互不串扰） ===")
pad.set_buttons(0x15, group=0)
pad.set_buttons(0x22, group=1)
pad.set_buttons(0x90, group=2)
for g in range(3):
    r = pad.sample(g)
    print("  组%d 期望 0x%02X -> current=0x%02X press=0x%02X returned=%s"
          % (g, pad.group_masks[g], r["current"], r["press"], r["returned"]))

print()
print("=== 2. 绑定资源并驱动真实折叠代码 ===")
M_S1 = 0x4000      # 任意探针掩码（真实值未知，见模块注释）
M_91 = 0x0002
pad.bind_resource(BIT_S1[0], GPIO_DEFAULT, M_S1)
pad.bind_resource(BIT_91[0], GPIO_DEFAULT, M_91)
print("  资源 0x42 -> OBJ=0x%08X" % pad.resource(BIT_S1[0]))
print("  资源 0x91 -> OBJ=0x%08X" % pad.resource(BIT_91[0]))

for lvl in (0, 1, 0, 1):
    pad.set_resource(BIT_S1[0], lvl)
    r3 = pad.collapse(3)
    print("  S1 电平=%d -> mode3 stopped=0x%08X status[5]=0x%02X bit4=%d"
          % (lvl, r3["stopped_at"] or 0, r3["status"][5], r3["bit"]))

print()
for lvl in (0, 1):
    pad.set_resource(BIT_91[0], lvl)
    r2 = pad.collapse(2)
    print("  0x91 电平=%d -> mode2 stopped=0x%08X status[5]=0x%02X bit7=%d"
          % (lvl, r2["stopped_at"] or 0, r2["status"][5], r2["bit"]))

print()
print("=== 3. 两位互不影响 ===")
pad.set_resource(BIT_S1[0], 1); pad.set_resource(BIT_91[0], 0)
pad.collapse(3); r = pad.collapse(2)
print("  S1=1, 0x91=0 -> status[5]=0x%02X (期望 bit4=1, bit7=0)" % r["status"][5])
pad.set_resource(BIT_S1[0], 0); pad.set_resource(BIT_91[0], 1)
pad.collapse(3); r = pad.collapse(2)
print("  S1=0, 0x91=1 -> status[5]=0x%02X (期望 bit4=0, bit7=1)" % r["status"][5])
