

def test_host_dram_window_is_mapped(core):
    """宿主那条 2 GB DRAM 段必须按 0x40000000-0x40C00000 裁出来映射进来。

    这一条是回归测试：`_map_from_host` 原先先判「size > 32 MB 就整段跳过」、后做裁剪，
    于是 2 GB 的 DRAM 段被整个跳过，第二核的 DRAM 根本没映射。后果有两层：
      1) 一写 0x40000000 就抛 UcError；
      2) on_unmapped 会按需补零页，第二核把 0x00000000 当成指令一路执行，
         在观测上伪装成「PC 在 DRAM 里线性推进 = 跑飞」。
    """
    from k3ii.engine.secondcore import DRAM
    host = IMG_HOST = None
    # 直接用本 fixture 的 uc 判断：DRAM 窗口首尾都必须可写
    core.uc.mem_write(DRAM[0], b"K3II")
    assert bytes(core.uc.mem_read(DRAM[0], 4)) == b"K3II"
    core.uc.mem_write(DRAM[1] - 4, b"TAIL")
    assert bytes(core.uc.mem_read(DRAM[1] - 4, 4)) == b"TAIL"


def test_host_dram_is_a_copy_of_the_host(core):
    """裁剪后映射进来的 DRAM 必须是宿主内容的拷贝，不是零页。"""
    import pathlib
    from k3ii.engine import snapshot as S2
    cpu2, _ = S2.restore(IMAGE.read_bytes(), S2.read(str(SNAP)),
                         mode="strict", with_devices=True)
    probe = 0x409F8008          # TCB 表基址，宿主里一定有内容
    host_word = int.from_bytes(bytes(cpu2.mu.mem_read(probe, 4)), "little")
    core_word = core.u32(probe)
    assert host_word == core_word, "宿主 0x%08X 第二核 0x%08X" % (host_word, core_word)
