
"""第二核执行器（k3ii/engine/secondcore.py）的验收。

它把一晚上摸索出来的东西固定下来：独立实例、内存计划、SVC 直投分派、PC 护栏、
资源登记表读取。测试只跑很短的一段，判据是「结构对了」，不是「跑得多远」。
"""

import pathlib

import pytest

from k3ii.engine import snapshot as S
from k3ii.engine.secondcore import (SecondCore, ENTRY, SVC_DISPATCH, CODE_RANGES)

ROOT = pathlib.Path(__file__).resolve().parents[1]
SNAP = ROOT / "_checkpoints" / "boot.k3s"
IMAGE = ROOT / "_analysis" / "p0_image.bin"


@pytest.fixture(scope="module")
def core():
    if not SNAP.exists() or not IMAGE.exists():
        pytest.skip("缺少启动检查点或解码镜像")
    cpu, _ = S.restore(IMAGE.read_bytes(), S.read(str(SNAP)),
                       mode="strict", with_devices=True)
    core = SecondCore(cpu)
    # 把宿主核挂在 core 上：既方便测试比对内存，也多一条强引用，
    # 避免 Uc 先于 LazyRam 释放时在下一次 mem_map 触发 access violation。
    core.host = cpu
    return core


def test_starts_at_the_core_entry(core):
    core.reset()
    assert core.pc == ENTRY == 0x02020100


def test_low_memory_is_private_and_zeroed(core):
    """低端 64 KB 必须留给 C-Core 自己装向量表（不能拷 A9 那张）。"""
    assert core.u32(0x00) == 0


def test_runs_and_does_not_derail(core):
    core.reset()
    st = core.run(20_000)
    assert st["guard"] is None, "PC 跑出了合法执行区 0x%08X" % (st["guard"] or 0)
    assert st["reason"] == "count"
    assert core.pc != 0


def test_installs_its_own_vector_table(core):
    """跑一小段之后，C-Core 会把它自己的向量表写进 0x0（IRQ 用 #0x14，A9 那张用 b 0x44）。"""
    core.reset()
    core.run(60_000)
    assert core.u32(0x00) == 0xE59FF018
    irq_word = core.u32(0x18)
    assert irq_word == 0xE59FF014, "IRQ 向量应为 ldr pc,[pc,#0x14]，实测 0x%08X" % (irq_word or 0)


def test_svc_goes_through_its_own_dispatcher(core):
    """SVC 直投：跑到有 SVC 的时候，计数里应该出现属于它自己的号段（0..0x10）。"""
    core.reset()
    core.run(200_000)
    assert core.svc, "20 万条里一次 SVC 都没有"
    assert all(0 <= n <= 0x10 for n in core.svc), "出现了不属于它的号段: %s" % (core.svc,)


def test_registers_hardware_resources(core):
    """跑到登记阶段后，资源表里应该有 gpio 那几个通道（0x31/0x32/0x33 是三组选通）。"""
    core.reset()
    for _ in range(30):
        if len(core.registry()) >= 200:
            break
        if core.run(10_000)["reason"] != "count":
            break
    reg = core.registry()
    assert len(reg) >= 200, "只登记了 %d 项" % len(reg)
    for rid, addr, mask in ((0x31, 0xD0002004, 0x08),
                            (0x32, 0xD0002004, 0x10),
                            (0x33, 0xD0002004, 0x20)):
        assert rid in reg, "资源 0x%02X 没登记" % rid
        _, got_addr, got_mask = reg[rid]
        assert (got_addr, got_mask) == (addr, mask), (
            "资源 0x%02X 实测 (0x%08X,0x%02X) 期望 (0x%08X,0x%02X)"
            % (rid, got_addr or 0, got_mask or 0, addr, mask))

# ---- 矩阵 24 位（需要构造 CMatrixSwitchService，稍慢） ---------------------

def test_switch_matrix_three_groups(core):
    """矩阵 24 位：应答器挂上之后，三组位图都能被固件读回。

    这条链路是：sample(mtx, g) -> 0x0209BE68 选通(写 0xD0002004)
                            -> 0x010026D8 串行读(0x30080011/13/14)
                            -> 位图落到 mtx+g+0x09
    """
    core.reset()
    core.watch_call(0x0209BDE4)          # CMatrixSwitchService 构造器
    core.attach_switch_matrix([0x15, 0x22, 0x90])
    for _ in range(120):
        if core.captured(0x0209BDE4):
            break
        if core.run(5_000)["reason"] != "count":
            break
    mtx = core.captured(0x0209BDE4)
    assert mtx, "没能跑到 CMatrixSwitchService 构造"
    got = []
    for g in range(3):
        core.call(0x0209BFE8, [mtx, g], limit=300_000)
        got.append(core.u8(mtx + g + 0x09))
    assert got == [0x15, 0x22, 0x90], "三组读回 %s" % ([hex(x) if x is not None else None for x in got],)


def test_matrix_follows_group_select(core):
    """换一组位图重跑，读回要跟着变（证明走的是「当前选中组」而不是固定值）。"""
    core.reset()
    core.watch_call(0x0209BDE4)
    core.attach_switch_matrix([0x01, 0x02, 0x04])
    for _ in range(120):
        if core.captured(0x0209BDE4):
            break
        if core.run(5_000)["reason"] != "count":
            break
    mtx = core.captured(0x0209BDE4)
    assert mtx
    first = []
    for g in range(3):
        core.call(0x0209BFE8, [mtx, g], limit=300_000)
        first.append(core.u8(mtx + g + 0x09))
    assert first == [0x01, 0x02, 0x04]


# ---- mode 0 全量折叠：AF / S2 / S1 三位同时验证 -----------------------------

def _setup_full(core, groups=(0x15, 0x22, 0x90)):
    core.reset()
    core.watch_call(0x0209BDE4)
    core.watch_call(0x0209C210)
    core.attach_switch_matrix(list(groups))
    for _ in range(120):
        if core.captured(0x0209BDE4) and core.captured(0x0209C210):
            break
        if core.run(5_000)["reason"] != "count":
            break
    return core.captured(0x0209BDE4), core.captured(0x0209C210)


def _setbit(core, addr, mask, on):
    v = core.u32(addr) or 0
    v = (v | mask) if on else (v & ~mask & 0xFFFFFFFF)
    core.uc.mem_write(addr, v.to_bytes(4, "little"))


def test_mode0_collapse_reads_all_three_buttons(core):
    """0x0209C720(obj, 0) 全量折叠：AF/S2/S1 三个电平各自独立地出现在 byte5 的位 0/1/4。"""
    mtx, sw = _setup_full(core)
    assert mtx and sw, "服务没构造出来"
    st = core.u32(sw + 0x80)
    assert st

    def collapse(af, s2, s1):
        _setbit(core, 0xD0002054, 0x01, af)
        _setbit(core, 0xD0002054, 0x02, s2)
        _setbit(core, 0xD000200C, 0x10, s1)
        core.call(0x0209C720, [sw, 0], limit=400_000)
        return core.u8(st + 5), core.u8(st + 0)

    b5, b0 = collapse(False, False, False)
    assert (b5 >> 0) & 1 == 0 and (b5 >> 1) & 1 == 0 and (b5 >> 4) & 1 == 0
    assert b0 == 0x15, "byte0 应该是矩阵组0 的位图，实测 0x%02X" % (b0 or 0)

    b5, _ = collapse(True, False, False)
    assert ((b5 >> 0) & 1, (b5 >> 1) & 1, (b5 >> 4) & 1) == (1, 0, 0), "只按 AF 时 byte5=0x%02X" % b5

    b5, _ = collapse(True, True, True)
    assert ((b5 >> 0) & 1, (b5 >> 1) & 1, (b5 >> 4) & 1) == (1, 1, 1), "三键全按时 byte5=0x%02X" % b5


 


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
    host = getattr(core, "host", None)
    assert host is not None, "fixture 应该把宿主核挂在 core.host 上"
    probe = 0x409F8008          # TCB 表基址，宿主里一定有内容
    host_word = int.from_bytes(bytes(host.mu.mem_read(probe, 4)), "little")
    core_word = core.u32(probe)
    assert core_word != 0, "第二核这边读到 0，说明窗口没同步"
    assert host_word == core_word, "宿主 0x%08X 第二核 0x%08X" % (host_word, core_word)

def test_default_svc_entry_gets_past_the_old_derail_point():
    """回归：默认 SVC 入口必须在 50 万条内**不跑进 DRAM**（旧行为约 41.9 万条就跳进 DRAM）。

    2026-12-05 定位到的根因：`UC_HOOK_INTR` 触发时 PC 已经越过 SVC 指令，
    旧代码把 lr_svc 写成 `pc + 4`，于是分派器 `ldr r2,[lr,#-4]` 读到的是
    **SVC 后面那条指令**，掩码后得到 0xA0F00E 这种荒谬号（实测），
    `cmp r2,#5` 不成立 -> `movs pc,lr` 直接返回，等于所有 SVC 都变成空操作；
    随后某次异常返回从栈上 pop 到上下文指针 0x40008120，`subs pc,lr,#4` 跳进 DRAM。

    修正后 LR = pc（这才是 lr_svc 的语义），分派器能读到真实号。

    2026-12-05 追加：`intno` 校准后，只有 `intno == 2` 才投 SVC（bkpt=7、smc=13，
    udf 与未映射访问都不走 intno）。改完之后 C-Core 不再在分派器里空转，
    但会在约 48 万条处撞上 **PC 护栏**（`pc=0x387FFC`，ITCM 之外）。
    那是一个**尚未解决的新问题**，不属于本测试要钉的回归点，所以这里
    允许 pc-guard，只断言「不跑进 DRAM」。
    """
    if not SNAP.exists() or not IMAGE.exists():
        pytest.skip("缺少启动检查点或解码镜像")
    cpu, _ = S.restore(IMAGE.read_bytes(), S.read(str(SNAP)),
                       mode="strict", with_devices=True)
    core = SecondCore(cpu)
    core.host = cpu
    core.reset()
    total = 0
    while total < 500_000:
        r = core.run(max_ins=50_000, timeout_s=30.0)
        total += 50_000
        assert r["reason"] in ("count", "pc-guard"), (
            "第 %d 条处异常停止：reason=%s pc=0x%08X" % (total, r["reason"], r["pc"]))
        if r["reason"] == "pc-guard":
            # 撞护栏时不再继续推进，但要保证不是“跑进 DRAM”那种旧 bug
            break
        assert not (0x40000000 <= r["pc"] < 0x40C00000), (
            "第 %d 条处跑进 DRAM：pc=0x%08X（旧 bug 复发）" % (total, r["pc"]))
    # 允许提前撞护栏（见 docstring）：本测试只钉「不跑进 DRAM」这一件事。
    assert total > 400_000, "第 %d 条就停了，连旧的 41.9 万条都没走到" % total

