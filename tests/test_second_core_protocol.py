# -*- coding: utf-8 -*-
"""第二核启动协议（E30/E31）的**静态证据钉子**。

为什么要这个文件：v15.0 收口里写了一条很硬的结论——
"镜像里有第二核的启动程序，但没有启动开关"。那条结论如果只写在文档里，
以后有人改文档、换镜像版本时没人会发现它漂了。这里把它钉成可重复的断言：

  * 只读镜像字节 + capstone 反汇编，**不需要模拟器、不需要检查点**；
  * 每条断言对应文档里的一个地址（v15.0 §3 的 E30/E31），断言失败就说明结论要重审。

实测结构（2026-12-13，_analysis/m23_boot_vec_dump*.py）：

    0x02000200  ldr r0,[pc,#0x248] / ldr r1,[pc,#0x248] / str r1,[r0]
    0x0200020C  mrc p15,0,r0,c0,c0,0        ; MIDR
    0x02000218  and r1,r0,r1                ; 掩码来自 RAM/表（不是立即数）
    0x02000224  cmp r1,r0
    0x02000228  bne 0x02000420              ; 「我不是 A9」-> 第二核路径
    ...
    0x02000420  ldr r0,[pc,#0x28] / ldr r1,[r0]      ; 读 0xC0001FFC
    0x02000428  ldr r2,[pc,#0xc8] / cmp r1,r2        ; 与 0xA55A5AA5 比
    0x02000430  bne 0x02000424                        ; 不等就继续等
    0x02000434  ldr r0,[pc,#0xc0] / bx r0            ; 跳到 0x02020100
    0x02020100  mrc p15,0,r0,c1,c0,0 / bic r0,r0,#0x80 / mcr ...  ; 清 SCTLR.B
"""

import pathlib
import struct

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
IMAGE = ROOT / "_analysis" / "p0_image.bin"
BASE = 0x02000000

need_image = pytest.mark.skipif(not IMAGE.exists(),
                                reason="缺少 _analysis/p0_image.bin（镜像不进 git）")

RESET_VECTOR = 0x02000200
SECOND_BRANCH = 0x02000420
SECOND_ENTRY = 0x02020100
HANDSHAKE_ADDR = 0xC0001FFC
HANDSHAKE_MAGIC = 0xA55A5AA5
A9_PART_MASK = 0x0000FFF0


@pytest.fixture(scope="module")
def img():
    if not IMAGE.exists():
        pytest.skip("缺少镜像")
    return IMAGE.read_bytes()


@pytest.fixture(scope="module")
def dis():
    cs = pytest.importorskip("capstone")
    md = cs.Cs(cs.CS_ARCH_ARM, cs.CS_MODE_ARM)
    md.skipdata = True
    return md


def _operands(md, img, addr, count=16):
    off = addr - BASE
    return [(i.address, i.mnemonic, i.op_str)
            for i in md.disasm(img[off:off + count * 4], addr)][:count]


# ---- 1) 镜像范围：只覆盖 ROM 段（TCM 不在镜像里是必然，不是缺失）-------
@need_image
def test_image_covers_only_rom_window(img):
    assert len(img) == 0x100F000, "镜像长度变了：%d" % len(img)
    assert BASE + len(img) == 0x0300F000
    assert BASE > 0x00300000, "0x00100000-0x00300000 是每核 TCM，不该在镜像里"


# ---- 2) 交班字与交班地址都在镜像里 -------------------------------------
@need_image
def test_handshake_magic_and_address_present(img):
    assert img.count(struct.pack("<I", HANDSHAKE_MAGIC)) > 0
    assert img.count(struct.pack("<I", HANDSHAKE_ADDR)) > 0


# ---- 3) 复位向量按 MIDR 判身份，且失败时跳第二核分支 ------------------
@need_image
def test_reset_vector_checks_midr_then_branches(img, dis):
    insns = _operands(dis, img, RESET_VECTOR, 12)
    text = ["%s %s" % (m, o) for _, m, o in insns]
    assert any(m == "mrc" and "c0, c0" in o for _, m, o in insns), text
    assert any(m == "and" for _, m, o in insns), text
    assert any(m == "cmp" for _, m, o in insns), text
    assert any(m == "bne" and "0x2000420" in o.replace("#", "") for _, m, o in insns), text
    assert A9_PART_MASK == 0x0000FFF0


# ---- 4) 第二核分支：等交班字 -> 跳 0x02020100 -------------------------
@need_image
def test_second_core_branch_waits_for_handshake_then_jumps(img, dis):
    insns = _operands(dis, img, SECOND_BRANCH, 10)
    text = ["%s %s" % (m, o) for _, m, o in insns]
    assert any(m == "cmp" for _, m, o in insns), text
    assert any(m == "bne" and "0x2000424" in o.replace("#", "") for _, m, o in insns), text
    assert any(m == "bx" for _, m, o in insns), "跳转必须是 bx rX（不是 b，说明目标来自字面量）"
    # 0x02020100 必须作为字面量出现（ldr r0,=0x02020100）
    assert img.count(struct.pack("<I", SECOND_ENTRY)) > 0


# ---- 5) 第二核入口第一步：清 SCTLR.B -----------------------------------
@need_image
def test_second_entry_clears_sctlr_b(img, dis):
    insns = _operands(dis, img, SECOND_ENTRY, 4)
    ops = [(m, o) for _, m, o in insns]
    assert ops[0][0] == "mrc" and "c1, c0" in ops[0][1], ops
    assert ops[1][0] == "bic" and "0x80" in ops[1][1], ops
    assert ops[2][0] == "mcr" and "c1, c0" in ops[2][1], ops


# ---- 6) "没有启动开关"：全镜像没有 SEV / WFE ----------------------------
@need_image
def test_no_sev_or_wfe_anywhere(img):
    words = struct.unpack("<%dI" % (len(img) // 4), img[:len(img) // 4 * 4])
    hits = [i for i, w in enumerate(words) if w in (0xE320F004, 0xE320F002)]
    assert hits == [], "镜像里出现了 SEV/WFE（第 %r 个字）—— 结案要重审" % hits[:8]


# ---- 7) 注册 API 恰好 8 处直接调用（E14 的钉子）------------------------
@need_image
def test_registration_api_has_exactly_eight_call_sites(img):
    target = 0x02135628
    sites = []
    for off in range(0, len(img) - 3, 4):
        w = struct.unpack_from("<I", img, off)[0]
        if (w >> 28) == 0xF or (w & 0x0F000000) != 0x0B000000:
            continue
        imm = w & 0xFFFFFF
        if imm & 0x800000:
            imm -= 0x1000000
        if BASE + off + 8 + imm * 4 == target:
            sites.append(BASE + off)
    assert len(sites) == 8, sites
    assert 0x0213B8F8 in sites and 0x02143AEC in sites

# ---- 8) 用 capstone 独立复核 E14（两条不同方法必须给同一个答案）--------
@need_image
def test_registration_sites_cross_checked_with_capstone(img, dis):
    "手写 BL 解码（扫描器）与 capstone 反汇编，两种方法必须给出同一组调用点。"
    from capstone import CS_ARCH_ARM, CS_MODE_ARM
    lo, hi = 0x02130000, 0x02150000          # 8 个站点都在这 128 KB 内
    cs = pytest.importorskip("capstone").Cs(CS_ARCH_ARM, CS_MODE_ARM)
    cs.skipdata = True          # 遇到数据要跳过，否则线性反汇编会提前停下
    text = img[lo - BASE: hi - BASE]
    found = set()
    for ins in cs.disasm(text, lo):
        if ins.mnemonic == "bl":
            try:
                # capstone 的 bl 操作数可能是十进制也可能是 0x… 十六进制，统一按 0 前缀解析
                target = int(ins.op_str.replace("#", "").strip(), 0)
            except ValueError:
                continue
            if target == 0x02135628:
                found.add(ins.address)
    assert found == {0x0213B8F8, 0x02140B2C, 0x02140DEC, 0x02140E08,
                     0x02141828, 0x02141894, 0x02143A48, 0x02143AEC}, sorted(found)
