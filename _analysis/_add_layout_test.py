

def test_format_status_shows_firmware_tick_field():
    "R03：状态栏并列显示固件自己的 tick 字段（fw_tick），与宿主 ticks 不混淆。"
    s = format_status({"ticks": 11401, "fw_tick": 5740})
    assert "ticks=11401" in s and "fw_tick=5740" in s
    assert s.index("ticks=") < s.index("fw_tick="), "宿主在前、固件字段紧跟其后"
    assert "fw_tick=-" in format_status({}), "读不到就显示占位，不许填假值"
