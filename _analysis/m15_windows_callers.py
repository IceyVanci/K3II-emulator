# -*- coding: utf-8 -*-
"""m15_windows_callers —— 全镜像扫描 BL/BLX(imm) 调用点，统计指定目标函数的调用者。
   ARM BL : (w & 0x0F000000)==0x0B000000   target = pc+8 + sext(imm24<<2)
   ARM BLX: (w & 0xFE000000)==0xFA000000   target = pc+8 + sext(imm24<<2) + (H<<1)
   线性扫描整镜像，命中后再用 capstone 确认该地址确实是 BL/BLX。"""
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
from capstone.arm import *

IMG = open(r"_analysis/p0_image.bin", "rb").read()
BASE = 0x02000000
N = len(IMG) // 4
words = struct.unpack_from("<%dI" % N, IMG, 0)

md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
md.detail = True

def sext(v, bits):
    if v & (1 << (bits - 1)):
        v -= (1 << bits)
    return v

def scan_calls():
    calls = {}   # target -> [site...]
    for i, w in enumerate(words):
        a = BASE + i * 4
        tgt = None
        if (w & 0x0F000000) == 0x0B000000:          # BL
            imm = sext(w & 0xFFFFFF, 24)
            tgt = (a + 8 + (imm << 2)) & 0xFFFFFFFF
        elif (w & 0xFE000000) == 0xFA000000:        # BLX imm
            imm = sext(w & 0xFFFFFF, 24)
            h = (w >> 24) & 1
            tgt = (a + 8 + (imm << 2) + (h << 1)) & 0xFFFFFFFF
        if tgt is None:
            continue
        if BASE <= tgt <= BASE + 0x2000000:
            calls.setdefault(tgt, []).append(a)
    return calls

calls = scan_calls()

# 用 capstone 复核：命中点的首条指令必须真是 bl/blx 且目标一致
def verify(a, tgt):
    for ins in md.disasm(bytes(IMG[a - BASE:a - BASE + 4]), a):
        if ins.mnemonic in ("bl", "blx") and ins.address == a:
            try:
                return ins.operands[0].imm == tgt
            except Exception:
                return False
    return False

TARGETS = {
    0x024F41A8: "drv_upload（门禁+描述块装配，写 0x20800000 一批寄存器）",
    0x024F4D14: "layer_upload（9 窗口上传）",
    0x024F4E94: "平面 16 位掩码展开 -> 0x20800{98,9C}/A8/AC/B8/BC",
    0x024F4F78: "几何/裁剪计算（W,H 相关）",
    0x024F3AD8 - 0x04: "0x024F3AD4 处的 bl 落在 0x024F4D14",
    0x024F3C20: "另一个直接摸 DPU 的函数",
    0x024F4050: "门禁/门铃一族",
    0x024F34A4: "DPU 相关函数（记录称 13 次引用）",
    0x024F2FB0: "DPU 相关函数（6 次）",
}
print("="*78)
print("调用点扫描（整个 %d MiB 镜像，%d 个字）" % (len(IMG)//(1024*1024), N))
print("="*78)
for t in sorted(TARGETS):
    sites = calls.get(t, [])
    good = [s for s in sites if verify(s, t)]
    print("0x%08X  %-52s  粗命中 %d / 复核通过 %d" % (t, TARGETS[t], len(sites), len(good)))
    for s in good:
        print("      被调用于 0x%08X" % s)
    print("")
