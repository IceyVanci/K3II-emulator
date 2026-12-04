from k3ii.board import build_devices, load


def test_board_loads():
    b = load("k3ii")
    assert b["image_base"] == 0x02000000
    assert b["reset_entry"] == 0x02000200
    assert b["boot_mirror"]["base"] == 0
    assert any(e["name"] == "dram" for e in b["ram"])


def test_every_region_has_evidence():
    b = load("k3ii")
    for key in ("ram", "sram"):
        for e in b[key]:
            assert e["evidence"].strip(), "区域 %s 没有 evidence" % e["name"]
    assert b["boot_mirror"]["evidence"].strip()
    for e in b["devices"]:
        assert e["evidence"].strip(), "设备 %s 没有 evidence" % e["name"]


def test_devices_do_not_overlap():
    b = load("k3ii")
    devs = build_devices(b)
    spans = sorted((d.base, d.base + d.size, d.name) for d in devs)
    for (a0, a1, an), (b0, b1, bn) in zip(spans, spans[1:]):
        assert a1 <= b0, "%s 与 %s 重叠" % (an, bn)


def test_ram_does_not_overlap_sram():
    b = load("k3ii")
    regions = [(e["base"], e["base"] + e["size"], e["name"])
               for e in b["ram"] + b["sram"] + [b["boot_mirror"]]]
    regions.sort()
    for (a0, a1, an), (b0, b1, bn) in zip(regions, regions[1:]):
        assert a1 <= b0, "%s 与 %s 重叠" % (an, bn)


def test_dram_ends_where_sram_begins():
    # 0x40000000 + 2 GiB = 0xC0000000 = SRAM 起始；这条边界是实测推出来的，不该漂
    b = load("k3ii")
    dram = [e for e in b["ram"] if e["name"] == "dram"][0]
    sram = b["sram"][0]
    assert dram["base"] + dram["size"] == sram["base"]
