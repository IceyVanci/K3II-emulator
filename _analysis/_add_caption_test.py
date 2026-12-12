

# ---- 界面上的常驻标注（诚实边界必须写死在界面里）--------------------
def test_each_source_carries_a_honesty_caption():
    from k3ii.ui.screen import (FirmwareFrameSource, FirmwareMenuSource,
                                FirmwareTextSource, StatePanelSource)

    menu = FirmwareMenuSource.caption
    assert "非自然调度" in menu and "排版与触发宿主" in menu, menu
    assert "固件字库渲染" in menu

    text = FirmwareTextSource.caption
    assert "宿主触发" in text and "非自然调度" in text

    frame = FirmwareFrameSource.caption
    assert "宿主触发" in frame and "非自然调度" in frame

    panel = StatePanelSource.caption
    assert "不是固件画面" in panel
