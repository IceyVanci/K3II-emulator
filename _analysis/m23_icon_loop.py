# -*- coding: utf-8 -*-
"""R04 静态第 12 步（收尾 2）：
  A. 「有循环 + 有 32bpp 字存储 + 取 >=0x02980000 的资源指针」的函数 = 真正的位图 blitter 候选
  B. 美术资源区最后的消费者 0x025AB310（它取 0x029E7AFA，紧跟 0x029E7B00 的递增表）在干什么
只读镜像。
"""
import sys, os, struct

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
IMG = os.path.join(HERE, "p0_image.bin")
BASE = 0x02000000
data = open(IMG, "rb").read()
END = BASE + len(data)
W = struct.Struct("<I").unpack_from
GLYPH_BLIT = 0x0282A940

from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)


def func_start(site, back=0x2000):
    x = site - 4
    lo = max(BASE, site - back)
    while x >= lo:
        if (W(data, x - BASE)[0] & 0xFFFF4000) == 0xE92D4000:
            return x
        x -= 4
    return None


def main():
    # A：先找所有含字存储的函数
    stores = {}
    for i in range(len(data) // 4):
        w = W(data, i * 4)[0]
        if (w >> 28) == 0xF:
            continue
        if (w & 0x0FF00FFF) == 0x04800004:
            fs = func_start(BASE + i * 4)
            if fs:
                stores.setdefault(fs, []).append(BASE + i * 4)
    print("=== A. 含 str Rt,[Rn],#4 的函数 %d 个 ===" % len(stores))

    rows = []
    for fs, addrlist in stores.items():
        off = fs - BASE
        code = data[off:off + 0x1000]
        # 循环：存在向后跳的 b/bcc（B 类指令，目标 < 自身地址）
        has_loop = False
        refs_hi = set()
        for ins in md.disasm(code, fs):
            if ins.mnemonic in ("b", "beq", "bne", "blt", "bgt", "ble", "bge", "blo", "bhi",
                                "bhs", "bls", "bmi", "bpl", "bcs", "bcc"):
                try:
                    t = int(ins.op_str.lstrip("#"), 16)
                except Exception:
                    continue
                if t < ins.address:
                    has_loop = True
            if "[pc" in ins.op_str:
                try:
                    s = ins.op_str.split("[pc,")[1].split("]")[0]
                    s = s.replace("#", "").replace(" ", "").replace("+", "")
                    imm = int(s, 16)
                    pool = ins.address + 8 + imm
                    if BASE <= pool <= END - 4:
                        v = W(data, pool - BASE)[0]
                        if 0x02980000 <= v < 0x0300F000:
                            refs_hi.add(v)
                except Exception:
                    pass
        if has_loop and refs_hi:
            rows.append((fs, len(addrlist), sorted(refs_hi)))
    print("  ┌ 有循环 ─ 且取了 >=0x02980000 数据指针 ─ 的函数：%d 个" % len(rows))
    for fs, n, refs in rows[:20]:
        tag = "  <== glyph_blit" if fs == GLYPH_BLIT else ""
        print("    0x%08X  字存储 %d 处  资源指针 %s%s"
              % (fs, n, ", ".join("0x%08X" % x for x in refs[:4]), tag))

    # B：最后的消费者
    print("")
    print("=== B. 0x025AB310（引用 0x029E7AFA 的函数）反汇编前 40 条 ===")
    off = 0x025AB310 - BASE
    for k, ins in enumerate(md.disasm(data[off:off + 40 * 4], 0x025AB310)):
        print("    %08X  %-8s %s" % (ins.address, ins.mnemonic, ins.op_str))
    print("")
    print("  0x029E7AE0 附近字节：")
    off = 0x029E7AE0 - BASE
    for i in range(0, 0x40, 16):
        c = data[off + i:off + i + 16]
        print("    %08X  %-47s |%s|" % (0x029E7AE0 + i, " ".join("%02X" % x for x in c),
              "".join(chr(x) if 32 <= x < 127 else "." for x in c)))


if __name__ == "__main__":
    main()
