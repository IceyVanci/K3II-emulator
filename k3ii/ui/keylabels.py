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
# --realscreen 的按键条（m50/m60）：6 个直读键 + LIVE + PLAY + 4WL/4WR/4WOK = **11 键 2 行**。
#   LIVE（m50）：固件矩阵 group0 位7 / 开关 0x06 的固件名（手册 Live View 是 K 键 —— 只作演示入口，不宣称等于真机 K 键）。
#   PLAY（m60）：**宿主演示键**（不是真机 Playback(3)；不进 MATRIX_LABELS / DIRECT_KEY_MODES → 走 _on_direct_without_fold）。
#   4WL/4WR/4WOK（m60）：固件矩阵键（m46 已有）；Playback 内作 ◀/▶/OK 的宿主演示语义。
REALSCREEN_KEY_ORDER = KEY_ORDER + ("LIVE", "PLAY", "4WL", "4WR", "4WOK")
