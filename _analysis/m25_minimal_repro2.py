# -*- coding: utf-8 -*-
"""M26w：最小复现 —— guest 写低端页 vs API 写低端页，谁让取指失败？"""
import struct, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import unicorn
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_CODE, UC_HOOK_INTR
from unicorn.arm_const import *
IMGB = "_analysis/p0_image.bin"
img = open(IMGB, "rb").read()
BASE = 0x02000000; LOW_SRC, LOW_LEN = 0x020D541C, 0x3DC0
SRC = 0x02001000
DST = 0x1000

def mkprog(kind):
    """在 0x02000000 处生成一段"把 SRC 拷到 DST(0x1000) 0x100 字节，然后跳到 0x1000"的程序。"""
    if kind == "ldm":
        body = [0xE59F0018, 0xE59F1018, 0xE3A02C01, 0xE8B00078, 0xE8A10078, 0xE2522004, 0x1AFFFFFB]
    else:  # str
        body = [0xE59F0018, 0xE59F1018, 0xE3A02C01, 0xE4903004, 0xE4813004, 0xE2522001, 0x1AFFFFFB]
    # 0x18: b 0x1000
    body.append(0xEA000000 | (((DST - (0x02000000 + len(body) * 4 + 8)) // 4) & 0xFFFFFF))
    body += [SRC, DST]
    return b"".join(struct.pack("<I", w) for w in body)

def uc_new():
    uc = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    uc.mem_map(0x00000000, 0x00010000)
    uc.mem_map(0x02000000, 0x00020000)
    uc.mem_map(0x40000000, 0x00100000)
    uc.reg_write(UC_ARM_REG_CPSR, 0x13 | 0xC0)
    uc.reg_write(UC_ARM_REG_SP, 0x40080000)
    return uc

def run(uc, entry, count, tag):
    seen, ev = [], []
    hs = [uc.hook_add(UC_HOOK_CODE, lambda u, a, s, x: (seen.append(a), u.emu_stop() if len(seen) >= count else None)),
          uc.hook_add(UC_HOOK_INTR, lambda u, no, x: (ev.append((no, u.reg_read(UC_ARM_REG_PC) & 0xFFFFFFFF)), u.emu_stop(), True)[2])]
    try:
        uc.emu_start(entry, 0, timeout=2_000_000, count=count); err = ""
    except Exception as exc:
        err = " ERR=%r" % (exc,)
    for h in hs:
        try: uc.hook_del(h)
        except Exception: pass
    print("   %-28s 执行=%r 事件=%r%s" % (tag, [hex(a) for a in seen], ev, err))

print("=== 变体 A：guest 用 LDM/STM 把 0x100 字节写进 0x1000，然后跳 0x1000 ===")
uc = uc_new()
uc.mem_write(0x02000000, mkprog("ldm"))
uc.mem_write(SRC, img[LOW_SRC - BASE: LOW_SRC - BASE + 0x100])
run(uc, 0x02000000, 12, "拷贝程序 12 条")
print("   0x1000 现在 = %s" % bytes(uc.mem_read(0x1000, 8)).hex())
run(uc, 0x1000, 2, "执行 0x1000")

print("\n=== 变体 B：guest 用 LDR/STR 写同样的字节，然后跳 0x1000 ===")
uc = uc_new()
uc.mem_write(0x02000000, mkprog("str"))
uc.mem_write(SRC, img[LOW_SRC - BASE: LOW_SRC - BASE + 0x100])
run(uc, 0x02000000, 10, "拷贝程序 10 条")
print("   0x1000 现在 = %s" % bytes(uc.mem_read(0x1000, 8)).hex())
run(uc, 0x1000, 2, "执行 0x1000")

print("\n=== 变体 C：API 写同样字节，然后跳 0x1000 ===")
uc = uc_new()
uc.mem_write(0x1000, img[LOW_SRC - BASE: LOW_SRC - BASE + 0x100])
run(uc, 0x1000, 2, "执行 0x1000")

print("\n=== 变体 D：guest LDM/STM 写 0x8000（同页组、不碰 0x0 起始段），然后跳 0x8000 ===")
uc = uc_new()
prog = mkprog("ldm")
# 把跳转目标改成 0x8000：重算最后一条 branch
body = [0xE59F0018, 0xE59F1018, 0xE3A02C01, 0xE8B00078, 0xE8A10078, 0xE2522004, 0x1AFFFFFB]
body.append(0xEA000000 | (((0x8000 - (0x02000000 + len(body) * 4 + 8)) // 4) & 0xFFFFFF))
body += [SRC, 0x8000]
uc.mem_write(0x02000000, b"".join(struct.pack("<I", w) for w in body))
uc.mem_write(SRC, img[LOW_SRC - BASE: LOW_SRC - BASE + 0x100])
run(uc, 0x02000000, 12, "拷贝程序 12 条")
print("   0x8000 现在 = %s" % bytes(uc.mem_read(0x8000, 8)).hex())
run(uc, 0x8000, 2, "执行 0x8000")
