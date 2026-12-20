# -*- coding: utf-8 -*-
"""机身按键 -> 固件按键 的映射（C2-3 联动）。

为什么单独一层：机壳是**界面示意**（body.py 已写死这句），它的按钮 id（`back.ok` 这类）
与固件眼里的键名（`KEY90` 这类）是两套东西。这一层只做翻译，且**只翻译有依据的**：

  * `back.menu -> KEY90`：固件开关 0x20 = MENU（CSwitchTestMode 名字），GPIO 0x90。
  * `back.af -> AF`：固件开关 0x1C = AF（GPIO 0xA0）。
  * `front.release -> S1`：快门半按 = 固件开关 0x1E SWS（GPIO 0x42）。

【2026-12-16 更正】旧表 back.ok→KEY91 / back.menu→KEY8F / back.play→KEY90 /
back.info→S1 / back.delete→S2 是**没有依据的示意映射**：固件开关名里 KEY8F(0x8F)=DISP、
KEY90(0x90)=MENU（不是反的）；S1/S2=快门半按(SWS)/全按(SWR)，不是 INFO/删除。
见 `_analysis/m44_keys_real_display.md`。

诚实边界：
  * 真机上的 OK / 删除 / INFO / 四向键走 24 位矩阵（4WOK/ERASE/INFO/4W…；见 d_keysemantics §2.1），
    不在这一层暴露的 6 个直读键里 ⇒ **不假映射**（返回 None 并给原因）。
  * 回放键：6 个直读键里没有已证实的对应（开关 0x21 固件测试没打印名字）⇒ 不猜。
  * `front.release` 只发半按 S1（SWS）；全按 S2（SWR）是另一条快路径，界面未做。
  * 这里说的是「点机身示意上的这个按钮，等价于点界面上的那个固件按键」；
    真机矩阵采样在 C-Core 段跑不到（项目边界），与这里的映射无关。
  * 没把握的按钮**不猜**：返回 None，界面提示「该机身按键未映射」。
"""

# 机身 part id -> 固件按键名（值必须出现在 k3ii.host.keypad.KEYS 里）
BODY_KEYMAP = {
    "back.menu": "KEY90",     # 背面 MENU = 固件开关 0x20 MENU（GPIO 0x90）
    "back.af": "AF",          # 背面 AF 按钮 = 固件开关 0x1C AF（GPIO 0xA0）
    "front.release": "S1",    # 正面快门按钮 -> 半按 SWS（开关 0x1E，GPIO 0x42）
}

# 明确不映射的（写出来，避免以后有人以为是漏了）
UNMAPPED_NOTE = {
    "back.dpad": "方向键 4WL/R/U/D 与中键 4WOK 是 24 位矩阵位；不在当前 6 个直读键里，暂不映射",
    "back.ok": "OK 键固件名 4WOK（矩阵 group0 bit0，开关 0x00）；不在 6 个直读键里",
    "back.info": "INFO 是矩阵 group0 bit5（开关 0x05）；不在 6 个直读键里（0x8F 的固件名 DISP，未证实同一键）",
    "back.delete": "删除键固件名 ERASE/AEMD（矩阵 group2 bit4，开关 0x0D）；不在 6 个直读键里",
    "back.play": "回放键在 6 个直读键里没有已证实的对应（开关 0x21 固件测试未打印名字）；不猜",
    "top.shutter": "顶部快门与正面快门是同一个物理键，已由 front.release 覆盖（只发半按 S1，全按 S2 未做）",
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
        from .keylabels import KEY_LABELS
        lab = KEY_LABELS.get(key, key)
        extra = "" if lab == key else " / %s" % lab
        return "%s -> 固件按键 %s%s（界面示意，非真机矩阵）" % (part_id, key, extra)
    note = UNMAPPED_NOTE.get(part_id)
    if note:
        return "%s 未映射：%s" % (part_id, note)
    return "%s 未映射（纯装饰）" % (part_id,)
