# -*- coding: utf-8 -*-
"""机身按键 -> 固件折叠按键 的映射（C2-3 联动）。

为什么单独一层：机壳是**界面示意**（body.py 已写死这句），它的按钮 id（`back.ok` 这类）
与固件眼里的键名（`KEY91` 这类）是两套东西。这一层只做翻译，且**只翻译我们确实验证过的键**：
`AF / S1 / S2 / KEY8F / KEY90 / KEY91` 都已在 keypad.py 里被证实能驱动固件的折叠代码。

诚实边界：
  * 真机上「背面 OK 键」走的是矩阵采样（C-Core 段，本项目跑不到），与这里的映射**无关**；
  * 这里说的是「点机身示意上的这个按钮，等价于点界面上的那个固件按键」；
  * 没把握的按钮**不猜**：返回 None，界面提示「该机身按键未映射」。
"""

# 机身 part id -> 固件按键名（值必须出现在 k3ii.host.keypad.KEYS 里）
BODY_KEYMAP = {
    "back.ok": "KEY91",       # 背面中央确认键
    "back.menu": "KEY8F",     # 背面 MENU
    "back.play": "KEY90",     # 背面播放键
    "back.info": "S1",        # 背面 INFO -> 半按
    "back.delete": "S2",      # 背面删除 -> 全按
    "front.release": "S1",    # 正面快门按钮 -> 半按（全按需要另一条线，暂不猜）
}

# 明确不映射的（写出来，避免以后有人以为是漏了）
UNMAPPED_NOTE = {
    "back.dpad": "方向键需要四个方向语义，固件侧未验证，暂不映射",
    "back.af": "AF 键与背面其它键的折叠路径未分别验证",
    "top.shutter": "顶部快门与正面快门是同一个物理键，已由 front.release 覆盖",
}


def key_for_body_part(part_id):
    "机身 part id -> 固件按键名；未映射返回 None（不猜）。"
    if not part_id:
        return None
    return BODY_KEYMAP.get(str(part_id))


def mapped_parts():
    "所有映射过的 part id（供测试与文档核对）。"
    return tuple(sorted(BODY_KEYMAP))


def describe(part_id):
    "给人看的说明：映射到哪个键，或为什么没映射。"
    key = key_for_body_part(part_id)
    if key:
        return "%s -> 固件按键 %s（界面示意，非真机矩阵）" % (part_id, key)
    note = UNMAPPED_NOTE.get(part_id)
    if note:
        return "%s 未映射：%s" % (part_id, note)
    return "%s 未映射（纯装饰）" % (part_id,)
