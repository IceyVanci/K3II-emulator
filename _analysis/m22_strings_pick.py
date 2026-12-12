# -*- coding: utf-8 -*-
"""R01 第一步：把固件文本库里可用作菜单文案的候选列出来（带镜像地址）。

复用 _analysis/decode_ui.py 的解码器（编码规则已由 0x02E4B000 语种表验证）。
只读，不改任何东西。
用法：py _analysis/m22_strings_pick.py
"""
import os, re, sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(os.path.dirname(HERE))          # decode_ui 里用相对路径读镜像
sys.path.insert(0, HERE)

import decode_ui

rows = []
for code, name, lo, hi in decode_ui.LANGS:
    for addr, text in decode_ui.extract(lo, hi):
        rows.append((code, addr, text))
print("全库条目 %d（17 段）" % len(rows))

# 只保留「像界面文案」的：3..16 字符、全大写或首字母大写、无重音
def ok(t):
    return 3 <= len(t) <= 16 and re.fullmatch(r"[A-Za-z][A-Za-z0-9 '\-\.,:/&()%]{2,}", t) and not re.search(r"[ÉÈÀÇ]", t)

cand = [(c, a, t) for c, a, t in rows if ok(t)]
print("可用候选 %d" % len(cand))

KW = ["MODE","QUALITY","METERING","BALANCE","FOCUS","DRIVE","FLASH","TIMER","FORMAT","RESET",
      "LANGUAGE","DATE","TIME","BRIGHT","LEVEL","SHARP","SATUR","CONTRAST","HIGHLIGHT","SHADOW",
      "NOISE","DISTORT","ABERR","LENS","CARD","FOLDER","FILE","PROTECT","COPY","ROTATE","SLIDE",
      "INDEX","DELETE","CANCEL","ENTER","BACK","NEXT","DISPLAY","PLAY","RECORD","MOVIE","LIVE",
      "VIEW","INFO","BATTERY","VERSION","FIRMWARE","SERIAL","SENSOR","DUST","PIXEL","MAP","AF",
      "AE","ISO","WB","EV","HDR","GRID","HISTOGRAM","SCALE","CUSTOM","SETTING","TOOL","COLOR",
      "SPACE","COMP","MIRROR","LOCK","SHUTTER","APERTURE","IMAGE","SAVE","LOAD","NEW","START"]
seen = {}
for c, a, t in cand:
    seen.setdefault(t.upper(), (c, a, t))
print("\n== 关键词命中（英文/大写）==")
hit = 0
for k in KW:
    got = [(key, v) for key, v in seen.items() if k in key]
    if got:
        line = ", ".join("%s@0x%08X(%s)" % (v[2], v[1], v[0]) for key, v in got[:4])
        print("  %-10s %s" % (k, line))
        hit += len(got)
print("命中条目合计 %d" % hit)

# 给一段「未识别16 / EN」段的原始清单，便于挑
print("\n== 段 ??(未识别16) + EN 的全部候选（3..16 字符，最多 120 条）==")
n = 0
for c, a, t in cand:
    if c in ("??", "EN") and a >= 0x02E38F53:
        print("   0x%08X  %-18s [%s]" % (a, t, c))
        n += 1
        if n >= 120:
            break
