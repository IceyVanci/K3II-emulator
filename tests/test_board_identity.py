"""板级描述的归属断言。

这些名字不是随便起的：每一个都来自取证（字符串 / 类名 / Dump 函数），
并且**推翻过我们自己的猜测**。测试钉住它们，防止以后又按旧猜测走错方向。

已经踩过的两次坑：
  1. 把 0xC600/0xC700 当成 DPU（显示端口）—— 实际是图像处理单元信息表驱动。
  2. 把 LVDS 当成主屏发送器 —— 实际更像传感器/LiveView 输入。
"""

from k3ii.board import load


def test_verified_device_names():
    b = load("k3ii")
    names = {d["name"] for d in b["devices"]}
    # 取证确认过的归属
    assert "usio" in names          # 控制台串口（TX 在 +0x54）
    assert "hdmi" in names          # 0x30018000，同页有 trace IO_HDMI
    assert "sric" in names          # 0x30070000，Scheduler SRIC Handshake NG
    assert "exiu" in names          # 0xFFF6F000，外部中断单元
    assert "imgproc0" in names      # 0xC6000000，图像处理单元
    assert "imgproc1" in names      # 0xC7000000


def test_no_device_is_still_called_dpu():
    """0xC600/0xC700 曾被误标成 DPU/显示端口，改名后不该再出现旧名。"""
    b = load("k3ii")
    names = {d["name"] for d in b["devices"]}
    assert "blk_c600" not in names
    assert "blk_c700" not in names


def test_evidence_mentions_the_correction():
    b = load("k3ii")
    for d in b["devices"]:
        if d["name"] in ("imgproc0", "imgproc1", "sric", "hdmi"):
            assert "取证" in d["evidence"] or "实测" in d["evidence"], \
                "%s 的 evidence 缺少取证说明" % d["name"]
