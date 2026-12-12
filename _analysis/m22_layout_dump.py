# -*- coding: utf-8 -*-
"""R02 / TASK-LAYOUT 步骤 1b：把 4 个 draw_string 调用点所在函数的代码按窗口反汇编，
供人工判读「有没有排版形态」。

用法：
    py _analysis/m22_layout_dump.py            # 全部 4 个
    py _analysis/m22_layout_dump.py 1          # 只看第 1 个（0-based）
"""
import sys, struct, os

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
IMG = os.path.join(ROOT, "_analysis", "p0_image.bin")
BASE = 0x02000000
DRAW_STRING = 0x0282AC54

from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM

SITES = [0x025C97BC, 0x0269F4DC, 0x0283EE6C, 0x02862900]


def load():
    return open(IMG, "rb").read()


def word(data, addr):
    off = addr - BASE
    if off < 0 or off + 4 > len(data):
        return None
    return struct.unpack_from("<I", data, off)[0]


def is_push_lr(w):
    return w is not None and (w & 0xFFFF4000) == 0xE92D4000


def is_pop_pc(w):
    return w is not None and (w & 0xFFFF8000) == 0xE8BD8000


def is_bx_lr(w):
    return w == 0xE12FFF1E


def find_func_start(data, call_addr, maxback=0x1000):
    a = call_addr - 4
    lo = max(BASE, call_addr - maxback)
    while a >= lo:
        w = word(data, a)
        if is_push_lr(w):
            return a
        if is_pop_pc(w) or is_bx_lr(w):
            return a + 4
        a -= 4
    return None


def dis(data, start, count, md):
    off = start - BASE
    if off < 0:
        return []
    code = data[off:off + count * 4]
    return list(md.disasm(code, start))


def show(ins_list, mark=(), limit=None):
    n = 0
    for ins in ins_list:
        if limit is not None and n >= limit:
            print("        ...")
            break
        m = ""
        if ins.address in mark:
            m = "   <<< " + mark[ins.address]
        print("  0x%08X  %-8s %s%s" % (ins.address, ins.mnemonic, ins.op_str, m))
        n += 1


def main():
    only = None
    if len(sys.argv) > 1 and sys.argv[1].isdigit():
        only = int(sys.argv[1])
    data = load()
    md = Cs(CS_ARCH_ARM, CS_MODE_ARM)

    for idx, site in enumerate(SITES):
        if only is not None and idx != only:
            continue
        s = find_func_start(data, site)
        print("\n" + "#" * 78)
        print("# 调用点 #%d  0x%08X   所属函数起点 0x%08X" % (idx, site, s if s else -1))
        print("#" * 78)
        if s is None:
            s = site - 0x100
        print("\n--- 函数开头 60 条 ---")
        show(dis(data, s, 60, md), mark={site: "CALL draw_string"})
        if site - s > 60 * 4:
            print("\n--- 调用点前 60 条 ---")
            show(dis(data, site - 60 * 4, 60, md), mark={site: "CALL draw_string"})
        print("\n--- 调用点后 40 条 ---")
        show(dis(data, site, 40, md), mark={site: "CALL draw_string"})


if __name__ == "__main__":
    main()
