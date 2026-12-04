# -*- coding: utf-8 -*-
"""A-1a 共用库：只读镜像做静态反汇编 / 引用搜索。

纪律：本文件不写镜像、不改模拟器状态，只读 p0_image.bin。
"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM, CS_MODE_32

IMAGE = "_analysis/p0_image.bin"
BASE = 0x02000000

_data = None


def image():
    global _data
    if _data is None:
        with open(IMAGE, "rb") as fh:
            _data = fh.read()
    return _data


def rd32(addr):
    off = addr - BASE
    return struct.unpack_from("<I", image(), off)[0]


def rd16(addr):
    off = addr - BASE
    return struct.unpack_from("<H", image(), off)[0]


def rdb(addr, n):
    off = addr - BASE
    return image()[off:off + n]


def in_image(addr, n=4):
    return BASE <= addr and addr - BASE + n <= len(image())


_md = None


def md():
    global _md
    if _md is None:
        _md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
        _md.detail = True
    return _md


def dis(start, count=40, stop=None):
    """反汇编 count 条（或到 stop 地址），返回 [(addr, bytes_hex, mnemonic, op_str)]"""
    out = []
    code = rdb(start, min(4 * count + 16, len(image()) - (start - BASE)))
    a = start
    for ins in md().disasm(code, start):
        if stop is not None and ins.address >= stop:
            break
        out.append((ins.address, bytes(ins.bytes).hex(),
                    ins.mnemonic, ins.op_str, ins))
        if len(out) >= count:
            break
    return out


def show(start, count=40, stop=None, mark=()):
    for addr, hx, mn, ops, ins in dis(start, count, stop):
        tag = " <<<" if addr in mark else ""
        print("  %08X  %-8s %-8s %s%s" % (addr, hx, mn, ops, tag))


# ---------------- 引用搜索 ----------------

def literal_refs(target, lo=BASE, hi=None):
    """找出「pc 相对 LDR 字面量池里存着 target」的所有引用点。

    判据（严格）：令 lit_off 为存放 target 的字地址，则存在一条
        ldr Rt, [pc, #imm]   在地址 A 上，满足 A + 8 + imm == lit_off
    返回 [(ins_addr, lit_addr, rt, mnemonic, op_str)]
    """
    if hi is None:
        hi = BASE + len(image())
    lit_addrs = []
    for off in range(0, len(image()) - 3, 4):
        if struct.unpack_from("<I", image(), off)[0] == target:
            lit_addrs.append(BASE + off)
    out = []
    for lit in lit_addrs:
        for A in range(lit - 0xFFC - 8, lit - 7, 4):
            if A < BASE or not in_image(A):
                continue
            ins = rd32(A)
            # ldr Rt,[pc,#imm] : bits27-20 = 0x59, Rn=1111, L=1, B=0
            #   掩码 0x0FFF0000 == 0x059F0000，U 在 bit23，imm12 在低 12 位
            if (ins & 0x0FFF0000) != 0x059F0000:
                continue
            if ins & (1 << 22):      # B=1 是 ldrb，不是取字
                continue
            imm = ins & 0xFFF
            pc8 = A + 8
            if ins & (1 << 23):      # U=1 加
                ea = (pc8 + imm) & 0xFFFFFFFF
            else:                    # U=0 减
                ea = (pc8 - imm) & 0xFFFFFFFF
            if ea == lit:
                out.append((A, lit, (ins >> 12) & 0xF))
    return out


def movwt_refs(target):
    """MOVW/MOVT 配对装 target。
    MOVW: cond 1110 0011 0000 imm4 Rd imm12
    MOVT: cond 1110 0011 0100 imm4 Rd imm12
    """
    out = []
    n = len(image())
    for off in range(0, n - 8, 4):
        w = struct.unpack_from("<I", image(), off)[0]
        if (w & 0x0FF00000) != 0x03000000:
            continue
        rd = (w >> 12) & 0xF
        lo = ((w >> 16) & 0xF) << 12 | (w & 0xFFF)
        A = BASE + off
        # 之后 1..8 条内找同 Rd 的 MOVT
        for k in range(1, 9):
            B = A + 4 * k
            if not in_image(B):
                break
            w2 = rd32(B)
            if (w2 & 0x0FF00000) != 0x03400000:
                continue
            rd2 = (w2 >> 12) & 0xF
            if rd2 != rd:
                continue
            hi = ((w2 >> 16) & 0xF) << 12 | (w2 & 0xFFF)
            v = (hi << 16) | lo
            if v == target:
                out.append((A, B, rd))
            break
    return out


def all_refs(target):
    """把 literal + movwt 合起来，去重后按地址排序。"""
    got = {}
    for A, lit, rt in literal_refs(target):
        got.setdefault(A, ["ldr-lit", rt, lit])
    for A, B, rd in movwt_refs(target):
        got.setdefault(A, ["movw/movt", rd, B])
    return [(A,) + tuple(v) for A, v in sorted(got.items())]


def is_func_start(addr, window=0x40):
    """判断 addr 像不像一个函数入口：前一条 4 字节若是 pc 写入 / 无条件跳转 / ret，
    或前面是不可达填充，则认为是入口。返回 (bool, 前一条指令文本)。"""
    prev = rd32(addr - 4) if in_image(addr - 4) else 0
    mn = ""
    for a, hx, m, o, ins in dis(addr - 4, 1):
        mn = "%s %s" % (m, o)
    # 常见的「函数结束」形状
    if mn.startswith("pop") and "pc" in mn:
        return True, mn
    if mn.startswith("bx") and "lr" in mn:
        return True, mn
    if mn.startswith("b ") or mn.startswith("bl "):
        return True, mn
    if prev in (0x00000000, 0xFFFFFFFF):
        return True, "0x%08X(填充)" % prev
    return False, mn
