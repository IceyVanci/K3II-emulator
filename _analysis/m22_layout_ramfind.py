# -*- coding: utf-8 -*-
"""R02 追加问题 · 第 4 步：解码到底发生在哪一侧？

(a) 在 P-resume 跑完 1.14e9 条之后的**模拟内存**里找明文菜单串（"SHARPNESS" 等）。
    找到 → 固件自己在某处解过码（可能启动期解码到 RAM）；找不到 → 本窗口内没有固件解码产物。
(b) 静态秩选「解码循环」候选函数：同时满足 ALU #0x1e + ldrb + strb + 回跳。
"""
import os, sys, struct, re

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for p in (ROOT, HERE):
    if p not in sys.path:
        sys.path.insert(0, p)

IMG = os.path.join(HERE, "p0_image.bin")
BASE = 0x02000000

from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM

ALU = {"add", "adds", "sub", "subs", "rsb", "rsbs", "mov", "movs", "movw",
       "orr", "and", "bic", "eor"}
IMM_RE = re.compile(r"#(0x[0-9a-fA-F]+|\d+)\b")


def last_imm(ops):
    ms = IMM_RE.findall(ops)
    return int(ms[-1], 0) if ms else None


def scan_ram():
    import profiles
    cpu, prof = profiles.build("P-resume")
    print("=== (a) 模拟内存里找明文菜单串（跑完 %d 条指令后）===" % cpu.ins)
    pats = [b"SHARPNESS", b"SATURATION", b"ENTER", b"PENTAX", b"WHITE BALANCE",
            b"SHARP", b"RESET", b"LANGUAGE", b"MENU"]
    hits = {p: [] for p in pats}
    regions = list(cpu.mu.mem_regions())
    print("  已映射内存区 %d 个" % len(regions))
    total = 0
    for lo, hi, perm in regions:
        size = hi - lo + 1
        if size > 0x4000000:      # >64 MB：跳过（避免超时）
            continue
        try:
            blob = bytes(cpu.mu.mem_read(lo, size))
        except Exception:
            continue
        total += size
        for p in pats:
            i = blob.find(p)
            while i >= 0 and len(hits[p]) < 6:
                hits[p].append(lo + i)
                i = blob.find(p, i + 1)
    print("  实际扫描 %d 字节" % total)
    for p in pats:
        print("  %-14r 命中 %d 处 %s" % (p, len(hits[p]),
              " ".join("0x%08X" % h for h in hits[p]) or "-"))


def rank_functions():
    data = open(IMG, "rb").read()
    md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
    md.skipdata = True
    print("\n=== (b) 静态秩选解码循环候选 ===")
    # 收集所有 ALU #0x1e 指令地址
    one_e = []
    for ins in md.disasm(data, BASE):
        if ins.mnemonic in ALU and "[" not in ins.op_str and last_imm(ins.op_str) == 0x1E:
            one_e.append(ins.address)
    print("  ALU #0x1e 指令 %d 条" % len(one_e))

    def word(a):
        o = a - BASE
        return struct.unpack_from("<I", data, o)[0] if 0 <= o <= len(data) - 4 else None

    def is_push_lr(w):
        return w is not None and (w & 0xFFFF4000) == 0xE92D4000

    def fstart(a, maxback=0x600):
        x = a - 4
        while x >= max(BASE, a - maxback):
            w = word(x)
            if is_push_lr(w):
                return x
            if w in (0xE12FFF1E,) or (w is not None and (w & 0xFFFF8000) == 0xE8BD8000):
                return x + 4
            x -= 4
        return None

    byfunc = {}
    for a in one_e:
        s = fstart(a)
        if s:
            byfunc.setdefault(s, []).append(a)
    print("  落在 %d 个函数起点上" % len(byfunc))

    ranked = []
    for s, hs in byfunc.items():
        o = s - BASE
        ins = list(md.disasm(data[o:o + 0x300], s))
        if not ins:
            continue
        end = ins[-1].address + 4
        ldrb = [i.address for i in ins if i.mnemonic == "ldrb"]
        strb = [i.address for i in ins if i.mnemonic == "strb"]
        back = [i.address for i in ins if i.mnemonic in ("b", "blt", "bne", "bhi", "bcs",
                                                        "blo", "bcc", "bgt", "bls", "beq")
                and i.op_str.startswith("#")
                and (int(i.op_str.lstrip("#"), 16) < i.address)]
        if ldrb and strb and back:
            ranked.append((s, len(hs), len(ldrb), len(strb), len(back), len(ins), hs[:3]))
    ranked.sort(key=lambda r: -r[2])
    print("  同时有 ldrb+strb+回跳 且含 ALU #0x1e 的函数：%d 个" % len(ranked))
    for s, n1e, nl, ns, nb, nins, hs in ranked[:12]:
        print("    0x%08X  #0x1e×%d ldrb=%d strb=%d 回跳=%d 指令≈%d  0x1e@%s"
              % (s, n1e, nl, ns, nb, nins, " ".join("0x%08X" % h for h in hs)))


if __name__ == "__main__":
    scan_ram()
    rank_functions()
