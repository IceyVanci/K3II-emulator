# -*- coding: utf-8 -*-
"""R04 静态第 15 步：界面 surface 消费者定性。
surface 结构：+0x08 像素缓冲指针、+0x0C uint16 宽、+0x10 uint16 高（0x02707650 一行 ldr r0,[r0,#8] 证明）。
问：那 30 个取 surface 缓冲指针的函数里，有几个含 32bpp 像素存储？
   若有，逐个看它们是「填充/清屏」还是「贴位图」。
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
SURF = 0x02707650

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
    # BL -> SURF 的调用者
    callers = set()
    for i in range(len(data) // 4):
        w = W(data, i * 4)[0]
        if (w >> 28) == 0xF or ((w >> 24) & 0xF) != 0xB:
            continue
        imm = w & 0xFFFFFF
        if imm & 0x800000:
            imm -= 0x1000000
        t = BASE + i * 4 + 8 + imm * 4
        if t == SURF:
            fs = func_start(BASE + i * 4)
            if fs:
                callers.add(fs)
    print("取 interface surface 的函数：%d 个" % len(callers))

    painters = {}
    for i in range(len(data) // 4):
        w = W(data, i * 4)[0]
        if (w >> 28) == 0xF:
            continue
        if (w & 0x0FF00FFF) == 0x04800004:
            fs = func_start(BASE + i * 4)
            if fs in callers:
                painters.setdefault(fs, []).append(BASE + i * 4)
    print("其中含 32bpp 字存储的：%d 个" % len(painters))
    for fs, h in sorted(painters.items(), key=lambda kv: -len(kv[1])):
        print("    0x%08X  %d 处  %s" % (fs, len(h), ", ".join("0x%08X" % x for x in h[:4])))

    print("")
    print("=== 对照：这 30 个函数里其它存储形态的命中数 ===")
    forms = [("strh Rt,[Rn],#2", 0x00C00002), ("strb Rt,[Rn],#1", 0x04C00001),
             ("str Rt,[Rn],#-4", 0x04000004)]
    for name, want in forms:
        hit = {}
        for i in range(len(data) // 4):
            w = W(data, i * 4)[0]
            if (w >> 28) == 0xF:
                continue
            if (w & 0x0FF00FFF) == want:
                f = func_start(BASE + i * 4)
                if f in callers:
                    hit.setdefault(f, []).append(BASE + i * 4)
        print("  %-18s -> %d 个函数" % (name, len(hit)))
        for f, h in list(hit.items())[:5]:
            print("      0x%08X  %d 处" % (f, len(h)))

    for fs in list(painters)[:2]:
        print("")
        print("  --- 候选 0x%08X 前 30 条 ---" % fs)
        off = fs - BASE
        for k, ins in enumerate(md.disasm(data[off:off + 30 * 4], fs)):
            print("    %08X  %-8s %s" % (ins.address, ins.mnemonic, ins.op_str))


if __name__ == "__main__":
    main()