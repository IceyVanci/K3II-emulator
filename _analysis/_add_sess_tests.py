# -*- coding: utf-8 -*-
import io
p = "tests/test_ui_session.py"
old = io.open(p, encoding="utf-8").read()
assert len(old) > 500, "读出来的内容太短，拒绝写"
add = "\n\n# ---- R03：describe() 必须把固件字段带出来（假内存，不需要模拟器）----\nclass _FakeMu:\n    def __init__(self, tick=1234, byte5=0xEF):\n        self.tick = int(tick)\n        self.byte5 = int(byte5)\n        self.reads = []\n\n    def mem_read(self, addr, size):\n        from k3ii.host import fwstate as F\n        self.reads.append((addr, size))\n        if addr == F.TICK_FIELD:\n            return self.tick.to_bytes(4, \"little\")[:size]\n        if addr == F.KEY_STATUS:\n            return bytes([0] * 5 + [self.byte5] + [0] * 7)[:size]\n        raise RuntimeError(\"unmapped\")\n\n\nclass FwMachine(FakeMachine):\n    def __init__(self, **kw):\n        super().__init__(**kw)\n        self.mu = _FakeMu()\n\n\ndef test_describe_includes_firmware_tick_and_key_byte():\n    from k3ii.ui.session import describe\n    st = describe(FwMachine())\n    assert st[\"fw_tick\"] == 1234\n    assert st[\"key_byte5\"] == 0xEF\n    assert st[\"ticks\"] == 3, \"宿主计数仍然在\"\n\n\ndef test_describe_without_memory_omits_firmware_fields():\n    from k3ii.ui.session import describe\n    st = describe(FakeMachine())          # 没有 mu\n    assert \"fw_tick\" not in st and \"key_byte5\" not in st\n\n\ndef test_boot_exposes_firmware_fields_to_ui():\n    s, m = make_session(FwMachine())\n    try:\n        st = s.boot(\"cold\")\n    finally:\n        s.close()\n    assert st.get(\"fw_tick\") == 1234 and st.get(\"key_byte5\") == 0xEF\n"
if "test_describe_includes_firmware_tick_and_key_byte" not in old:
    io.open(p, "w", encoding="utf-8", newline="\n").write(old + add)
    print("appended", len(add))
else:
    print("already present")
