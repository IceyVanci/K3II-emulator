# -*- coding: utf-8 -*-
"""肩屏（机身顶面 LCD）的内容层：**纯函数**，只把真实状态排成几行短文本。

为什么不做「段码像素」：固件的字形格是 24x48 像素，而顶面肩屏在机身示意里只有约 40 像素高，
整数抽样放不下（抽 2 会只剩 24 px 且字形缺行）。所以这一层明确是**宿主绘制**的文本，
不是固件画的，界面上必须带标注（见 LABEL）。

内容纪律：只写**模拟器真的知道**的数字（tick / 指令数 / DPU 帧数 / 按键脏标记），
绝不编造 ISO、快门速度、光圈这类相机实拍参数 —— 那些在模拟器里没有来源。
"""

LABEL = "肩屏：宿主绘制（非固件像素）"

# 肩屏一行最多放几个字符（按机身示意里 top.lcd 的宽度与 9 px 等宽字估算）
MAX_CHARS = 9


def _short(v, limit=MAX_CHARS):
    if v is None:
        return "-"
    s = str(v)
    if len(s) <= limit:
        return s
    # 超长就保留低位（tick/ins 的有效信息在尾部增长）
    return s[-limit:]


def shoulder_lines(state, max_lines=3, shot=None):
    """真实状态 -> 肩屏文本（默认三行；机身示意里肩屏很矮时调用方可以只要前两行）。

    `shot` 是「快门计数」：传了整数就把第三行换成 `S <次数>`，
    这样按下快门时肩屏能**立刻**看得见反应（不用等状态轮询）。
    仍然只写模拟器真的知道的数字 —— 快门次数是界面计数，不是相机存储的张数。
    """
    st = dict(state or {})
    n = max(1, min(3, int(max_lines)))
    # T = 固件的 tick **字段**（0x403081E0，由固件 IRQ 链递增）；没有就退回宿主计数器。
    fw_tick = st.get("fw_tick")
    t = "T " + _short(fw_tick if fw_tick is not None else st.get("ticks"))
    f = "F " + _short(st.get("frames") if st.get("frames") is not None else "-")
    k = "K " + _short("DIRTY" if st.get("keys") == "dirty"
                      else ("CLEAN" if st.get("keys") else "-"))
    if shot is None:
        return (t, f, k)[:n]
    # 有快门计数时**保证它一定可见**：肩屏只有两行时用 S 顶掉 F，只剩一行时只显示 S。
    s = "S " + _short(shot)
    if n <= 1:
        return (s,)
    return (t, s) if n == 2 else (t, f, s)


def shoulder_layout(rect, lines, pad=3):
    """把三行文本摆进肩屏矩形，返回 [(text, x, y), ...]（Tk 文本锚点用居中）。

    纯几何：不依赖 Tk，测试可以直接断言「都在矩形内」。
    """
    rx, ry, rw, rh = [float(v) for v in rect]
    n = max(1, len(lines))
    step = (rh - 2 * pad) / n
    out = []
    for i, text in enumerate(lines):
        # 奇数行右移一点，视觉上更像真实肩屏的分栏排布（纯装饰）
        dx = rx + rw * (0.5 + (0.06 if i % 2 else -0.06))
        dy = ry + pad + step * (i + 0.5)
        out.append((text, dx, dy))
    return out
