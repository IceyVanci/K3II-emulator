
# -*- coding: utf-8 -*-
"""A-0b 验收：用【实测】的资源表驱动真固件，不用任何手工绑定。"""
import sys, os
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(here))
from k3ii.engine import snapshot as S
from k3ii.host.keypad import KeyPad, KEY_RESOURCES, BIT_S1, BIT_91

IMG = os.path.join(here, "p0_image.bin"); CK = os.path.join(os.path.dirname(here), "_checkpoints", "boot.k3s")
c, _ = S.restore(open(IMG,"rb").read(), S.read(CK), mode="strict", with_devices=True)
pad = KeyPad(c)
print("=== 1. 默认绑定来自实测登记表 ===")
for rid in (0x31, 0x32, 0x33, 0x42, 0x8F, 0x90, 0x91, 0xA0, 0xA1):
    o = pad.resource(rid)
    print("  id 0x%03X -> 地址 0x%08X 掩码 0x%02X" % (rid, pad._get32(o+0x10), pad._get32(o+0x24)))
print()
print("=== 2. 不用 bind，直接给 S1 上电平（0xD000200C bit4）===")
for lvl in (0, 1, 0, 1):
    pad.set_resource(0x42, lvl)
    r = pad.collapse(3)
    print("  S1 电平=%d -> status[5]=0x%02X bit4=%d" % (lvl, r["status"][5], r["bit"]))
print()
print("=== 3. 0x91（0xD0002044 bit7，mode 2）===")
for lvl in (0, 1):
    pad.set_resource(0x91, lvl)
    r = pad.collapse(2)
    print("  0x91 电平=%d -> status[5]=0x%02X bit7=%d" % (lvl, r["status"][5], r["bit"]))
print()
print("=== 4. 板级设备影子与映射内存一致 ===")
pad.set_resource(0xA0, 1); pad.set_resource(0xA1, 1)
dev = pad._gpio_device()
print("  设备影子 0xD0002054..57 = %08X" % dev.word(0x54))
print("  映射内存 0xD0002054    = %08X" % pad._get32(0xD0002054))
print("  两者一致: %s" % (dev.word(0x54) == pad._get32(0xD0002054)))
