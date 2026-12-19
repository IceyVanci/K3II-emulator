# -*- coding: utf-8 -*-
"""界面按键的显示标签与固件开关名（2026-12-16；证据见 `_analysis/m44_keys_real_display.md`）。

依据（全部可复核）：
  * 固件开关表 0x020BE3F0（50 项 {byte, mask}）：0x1C→byte5.bit0(0x01)、0x1D→bit1(0x02)、
    0x1E→bit4(0x10)、0x1F→bit5(0x20)、0x20→bit6(0x40)、0x21→bit7(0x80)（本文件逐项读过镜像）。
  * CSwitchTestMode（固件自己的开关测试；`_analysis/d_keysemantics.md` §3 已抽表）：
    0x1C=AF、0x1D=SWR、0x1E=SWS、0x1F=DISP、0x20=MENU；**0x21 没有打印名字**。
  * GPIO 资源 → 状态位（`d_keysemantics.md` §2.2–2.3；`k3ii/host/keypad.py` 的 `KEYS`）：
    0xA0→bit0、0xA1→bit1、0x42→bit4、0x8F→bit5、0x90→bit6、0x91→bit7。
  ⇒ 界面内部键名（AF/S1/S2/KEY8F/KEY90/KEY91）保持不动（调用方/测试沿用）；
    **只换显示标签**：0x8F=DISP、0x90=MENU（有固件名）；S1=快门半按(SWS)、S2=快门全按(SWR)。
    0x91→开关 0x21 的固件名没打印，**不编**：界面仍显示 KEY91。
"""

KEY_ORDER = ("AF", "S1", "S2", "KEY8F", "KEY90", "KEY91")

# 内部键名 -> 固件开关 ID（0x020BE3F0 的索引）
SWITCH_IDS = {"AF": 0x1C, "S2": 0x1D, "S1": 0x1E, "KEY8F": 0x1F, "KEY90": 0x20, "KEY91": 0x21}

# 内部键名 -> CSwitchTestMode 打印的固件名字（None = 固件测试未打印，不编）
FIRMWARE_NAMES = {"AF": "AF", "S2": "SWR", "S1": "SWS", "KEY8F": "DISP", "KEY90": "MENU", "KEY91": None}

# 界面按钮上实际显示的短标签
KEY_LABELS = {"AF": "AF", "S1": "S1 半按", "S2": "S2 全按",
              "KEY8F": "DISP", "KEY90": "MENU", "KEY91": "KEY91"}

# ---- 24 位矩阵的导航键（m46，2026-12-16 晚）--------------------------------
# 固件名（CSwitchTestMode）：4WOK/4WL/4WR/4WU/4WD = group0 位 0..4（见 k3ii/host/keypad.MATRIX_KEYS）。
# 方位短注（上/下/左/右）是手册语义的提示，物理行列未实机核实。
NAV_KEY_ORDER = ("4WU", "4WD", "4WL", "4WR", "4WOK")
MATRIX_LABELS = {"4WU": "4WU 上", "4WD": "4WD 下", "4WL": "4WL 左",
                 "4WR": "4WR 右", "4WOK": "4WOK", "LIVE": "LIVE"}
# --fwmenu / --camera 的按键条：6 个直读键 + 5 个矩阵导航键
FWMENU_KEY_ORDER = KEY_ORDER + NAV_KEY_ORDER
# --realscreen 的按键条（m50/m60/v34）：6 个直读键 + LIVE + PLAY + 4WU/4WD/4WL/4WR/4WOK = **13 键 2 行（7+6）**。
#   LIVE（m50）：固件矩阵 group0 位7 / 开关 0x06 的固件名（手册 Live View 是 K 键 —— 只作演示入口，不宣称等于真机 K 键）。
#   PLAY（m60）：**宿主演示键**（不是真机 Playback(3)；不进 MATRIX_LABELS / DIRECT_KEY_MODES → 走 _on_direct_without_fold）。
#   4WL/4WR/4WOK（m60）：固件矩阵键（m46 已有）；Playback 内作 ◀/▶/OK 的宿主演示语义。
REALSCREEN_KEY_ORDER = KEY_ORDER + ("LIVE", "PLAY", "4WU", "4WD", "4WL", "4WR", "4WOK")

# ---- v22：窗口内常驻按键说明（非 realscreen 源/通用兜底）-----------------------------
# realscreen 源的上下文说明在 realscreen.REALSCREEN_KEY_LEGEND / RealStatusSource.key_help_text()；
# 其它界面（--camera/--fwmenu/固件菜单等）用这份逐键短说明。
KEY_HELP = {
    "AF": "AF 直读键（固件名 AF/0x1C）；当前界面页是否动作由页面决定",
    "S1": "S1 半按快门（SWS→mode3 byte5.bit4）；界面页动作由页面决定",
    "S2": "S2 全按快门（SWR/0x1D）；界面页动作由页面决定",
    "KEY8F": "KEY8F=DISP（固件 0x1F）；显示/页面切换由当前界面源决定",
    "KEY90": "KEY90=MENU（固件 0x20）；菜单确认/返回视模式而定",
    "KEY91": "KEY91（0x21 未命名；mode2）；界面页动作由页面决定",
    "LIVE": "LIVE：Live View 宿主演示入口（非真机 K 键）",
    "PLAY": "PLAY：Playback 宿主演示键（非真机回放键）",
    "4WL": "4WL 左：矩阵导航键（左移/上一页/上一项，视页面而定）",
    "4WR": "4WR 右：矩阵导航键（右移/下一页/下一项，视页面而定）",
    "4WOK": "4WOK 确认：矩阵导航键（确认/进入，视页面而定）",
    "4WU": "4WU 上：矩阵导航键（上移；宿主演示菜单页选条目/子项）",
    "4WD": "4WD 下：矩阵导航键（下移；宿主演示菜单页选条目/子项）",
}


def generic_key_help(order):
    """非 realscreen 源/通用兜底的一行按键说明（显示标签=短说明）。"""
    parts = []
    for k in order:
        label = KEY_LABELS.get(k, MATRIX_LABELS.get(k, k))
        parts.append("%s：%s" % (label, KEY_HELP.get(k, "（无说明）")))
    return "按键说明（当前界面通用）：" + " ｜ ".join(parts)
