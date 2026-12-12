

# ---- 8) 用 capstone 独立复核 E14（两条不同方法必须给同一个答案）--------
@need_image
def test_registration_sites_cross_checked_with_capstone(img, dis):
    "手写 BL 解码（扫描器）与 capstone 反汇编，两种方法必须给出同一组调用点。"
    from capstone import CS_ARCH_ARM, CS_MODE_ARM
    lo, hi = 0x02130000, 0x02150000          # 8 个站点都在这 128 KB 内
    cs = pytest.importorskip("capstone").Cs(CS_ARCH_ARM, CS_MODE_ARM)
    text = img[lo - BASE: hi - BASE]
    found = set()
    for ins in cs.disasm(text, lo):
        if ins.mnemonic == "bl":
            try:
                target = int(ins.op_str.replace("#", ""), 16)
            except ValueError:
                continue
            if target == 0x02135628:
                found.add(ins.address)
    assert found == {0x0213B8F8, 0x02140B2C, 0x02140DEC, 0x02140E08,
                     0x02141828, 0x02141894, 0x02143A48, 0x02143AEC}, sorted(found)
