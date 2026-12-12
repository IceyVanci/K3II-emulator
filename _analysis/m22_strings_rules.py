# -*- coding: utf-8 -*-
"""R01 探针：正确解码规则验证 + 字库有没有小写字形。

1) 解码规则：实测字节全部满足 c = stored + 0x1E（不是旧文档里的「首字符 -0x1E、其余 +2」）。
   旧规则会把大写字母解成数字/符号（S->3, O->/），因为它是在「强行转大写」。
2) 字库大小写：分别用固件 draw_string 画 "Sharpness" 与 "SHARPNESS"，比较像素指纹。
用法：py _analysis/m22_strings_rules.py
"""
import os, sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, ROOT)

IMG = open(os.path.join(HERE, "p0_image.bin"), "rb").read()
BASE = 0x02000000


def dec(addr):
    out = []
    i = addr - BASE
    while True:
        b = IMG[i]
        if b == 0:
            break
        out.append(chr((b + 0x1E) & 0xFF))
        i += 1
    return "".join(out)


print("== 1) +0x1E 解码抽样 ==")
for addr in (0x02E4C369, 0x02E4C340, 0x02E4BA42, 0x02E4B964, 0x02E4B895,
             0x02E4BAED, 0x02E4BB2A, 0x02E0226E, 0x02DE5EE0, 0x02E4D56A):
    print("   0x%08X  %r" % (addr, dec(addr)))

print("\n== 2) 字库大小写 ==")
import profiles
cpu, prof = profiles.build("P-cold")
from k3ii.host.fwtext import FirmwareText, WHITE, BLACK
ft = FirmwareText(cpu)
for text in ("Sharpness", "SHARPNESS", "Save", "SAVE", "aeiou", "AEIOU"):
    buf = ft.draw(text, col=0, line=0, lines=1, color=WHITE, bg=BLACK)
    st = ft.stats(buf)
    print("   %-10r 非零像素 %5d  颜色数 %2d  指纹 %s" %
          (text, st["nonzero"], len(st["colors"]),
           hex(sum((i * 7 + 3) * v for i, v in enumerate(sorted(st["colors"]))) & 0xFFFFFFFF)))
