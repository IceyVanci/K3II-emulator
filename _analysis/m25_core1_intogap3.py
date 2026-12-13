# -*- coding: utf-8 -*-
"""M26c：0x0100F3A8 -> b 0x3C 这条链（含 ROM 原始字节、低端向量表、执行轨迹）。"""
import os, struct, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, ROOT)
from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE
from unicorn.arm_const import *
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
from k3ii.engine.cpu import Cpu
from k3ii.engine import secondcore as SC2

IMG = os.path.join(HERE, "p0_image.bin"); img = open(IMG, "rb").read()
BASE = 0x02000000; RESET, HANDOFF, SPIN_LD = 0x02000200, 0xC0001FFC, 0x02000424
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)

def w32(off): return struct.unpack_from("<I", img, off)[0]

def btarget(addr, word):
    if (word >> 25) & 7 == 5:
        imm = word & 0xFFFFFF
        if imm & 0x800000: imm -= 0x1000000
        return (addr + 8 + (imm << 2)) & 0xFFFFFFFF
    return None

def fmt_word(addr, word, tag=""):
    txt = "??"
    for i in md.disasm(word.to_bytes(4, "little"), addr):
        txt = "%s %s" % (i.mnemonic, i.op_str); break
    t = btarget(addr, word)
    return "0x%08X  %08X  %-24s %s%s" % (addr, word, txt,
                                         ("->0x%08X" % t) if t is not None else "",
                                         ("   [" + tag + "]") if tag else "")

print("=== 1) 三个关键字的 ROM 原始内容 ===")
print("  " + fmt_word(0x020E7C08, w32(0x020E7C08 - BASE), "0x0100F3A8 的 ROM 源"))
print("  " + fmt_word(0x020D541C + 0x3C, w32(0x020D541C + 0x3C - BASE), "entry#00 写入 0x3C 的字"))

print("\n=== 2) entry#00 的源（=将来 0x0）前 0x60 字节 ===")
for a in range(0x020D541C, 0x020D541C + 0x60, 4):
    print("   " + fmt_word(a, w32(a - BASE), "-> 0x%03X" % (a - 0x020D541C)))

print("\n=== 3) 跑起来看轨迹 ===")
host = Cpu(img); host.timer_enable = False
got = {"v": None}
def on_w(u, a, address, size, value, user):
    if address <= HANDOFF < address + size and value: got["v"] = value & 0xFFFFFFFF
hh = host.mu.hook_add(UC_HOOK_MEM_WRITE, on_w)
host.run(entry=RESET, max_ins=700_000); host.mu.hook_del(hh)

sc = SC2.SecondCore(host, entry=RESET, sp=0xC0008000, svc_entry="lr_pc")
uc = sc.uc
seq = []
st = {"n": 0, "spin": 0, "del": False, "hit": 0, "after": 0}
def on_code(u, address, size, user):
    st["n"] += 1
    if address == SPIN_LD:
        st["spin"] += 1
        if not st["del"] and st["spin"] >= 2:
            u.mem_write(HANDOFF, got["v"].to_bytes(4, "little")); st["del"] = True
    if not st["hit"]:
        seq.append(address)
        if len(seq) > 40: seq.pop(0)
        if address == 0x0100F3A8:
            st["hit"] = st["n"]
    else:
        st["after"] += 1
        seq.append(address)
        if st["after"] >= 5:
            u.emu_stop()
uc.hook_add(UC_HOOK_CODE, on_code)
sc.reset(); uc.reg_write(UC_ARM_REG_PC, RESET); sc.pc = RESET
while st["n"] < 1_300_000 and st["after"] < 5:
    r = sc.run(max_ins=100_000, timeout_s=90.0)
    if r["reason"] != "count" or r["guard"]: break

print("  命中 0x0100F3A8 发生在第 %d 条（0=没命中）" % st["hit"])
print("  LR=0x%08X SP=0x%08X CPSR=0x%08X"
      % (uc.reg_read(UC_ARM_REG_LR) & 0xFFFFFFFF, uc.reg_read(UC_ARM_REG_SP) & 0xFFFFFFFF,
         uc.reg_read(UC_ARM_REG_CPSR) & 0xFFFFFFFF))
print("  轨迹（后 22 条，含之后的 5 条）：")
for a in seq[-22:]:
    w = None
    try: w = struct.unpack("<I", bytes(uc.mem_read(a, 4)))[0]
    except Exception: pass
    if w is None:
        print("    0x%08X  （读不出）" % a)
    else:
        print("    " + fmt_word(a, w))
print("\n=== 4) 停下时 0x0..0x60 的实际内存（entry#00 应该已填）===")
try:
    print("   " + bytes(uc.mem_read(0, 0x60)).hex())
except Exception as exc:
    print("   读 0x0 失败：%r" % (exc,))
print("  映射区是否含 0x0：%s" % any(b == 0 for b, e, p in uc.mem_regions()))
