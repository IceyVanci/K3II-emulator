# -*- coding: utf-8 -*-
"""M26b：把"进入 0x00100000"前那条跳转彻底钉死（含自修改/译码歧义的排除）。"""
import collections, os, struct, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, ROOT)
from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE, UC_HOOK_INTR
from unicorn.arm_const import *
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
from k3ii.engine.cpu import Cpu
from k3ii.engine import secondcore as SC2

IMG = os.path.join(HERE, "p0_image.bin"); img = open(IMG, "rb").read()
BASE = 0x02000000; RESET, HANDOFF, SPIN_LD = 0x02000200, 0xC0001FFC, 0x02000424
GAP_LO, GAP_HI = 0x00100000, 0x00102800
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)

def u32(buf, off):
    return struct.unpack_from("<I", buf, off)[0]

def dis(buf_or_mu, addr):
    if isinstance(buf_or_mu, (bytes, bytearray)):
        b = buf_or_mu[addr - BASE: addr - BASE + 4] if BASE <= addr < BASE + len(buf_or_mu) else None
    else:
        try: b = bytes(buf_or_mu.mem_read(addr, 4))
        except Exception: b = None
    if not b or len(b) < 4: return "（读不出）", None
    i = next(md.disasm(b, addr), None)
    if not i: return "?? %s" % b.hex(), None
    tgt = None
    if i.operands and i.operands[0].type == 2:  # ARM_OP_IMM
        tgt = i.operands[0].imm
    return "%s %s" % (i.mnemonic, i.op_str), tgt

# ---- 1) 初始化表全量（用于找 code SRAM 的原始来源）----
print("=== init 表 0x020D524C 全量（16 项，防漏读）===")
for k in range(16):
    o = 0x020D524C - BASE + k * 16
    fn, a1, a2, a3 = (u32(img, o), u32(img, o + 4), u32(img, o + 8), u32(img, o + 12))
    print("  #%02d  %08X %08X %08X %08X   (dst=0x%08X len=0x%X fn=0x%08X)"
          % (k, fn, a1, a2, a3, a1, a2, a3))

host = Cpu(img); host.timer_enable = False
got = {"v": None}
def on_w(u, a, address, size, value, user):
    if address <= HANDOFF < address + size and value:
        got["v"] = value & 0xFFFFFFFF
hh = host.mu.hook_add(UC_HOOK_MEM_WRITE, on_w)
host.run(entry=RESET, max_ins=700_000)
host.mu.hook_del(hh)
print("\nA9 交班字 = 0x%08X" % (got["v"] or 0))

sc = SC2.SecondCore(host, entry=RESET, sp=0xC0008000, svc_entry="lr_pc")
uc = sc.uc
ring = collections.deque(maxlen=4096)
st = {"n": 0, "spin": 0, "del": False, "stop": False, "entry": None,
      "hits": collections.Counter(), "faults": []}
WATCH = 0x0100F3A8

def on_code(u, address, size, user):
    st["n"] += 1
    if address == SPIN_LD:
        st["spin"] += 1
        if not st["del"] and st["spin"] >= 2:
            u.mem_write(HANDOFF, got["v"].to_bytes(4, "little")); st["del"] = True
    if st["stop"]: return
    ring.append(address)
    if address == WATCH:
        st["hits"]["watch"] += 1
        st["hits"]["watch_word_%08X" % u32(bytes(u.mem_read(address, 4)), 0)] += 1
    if GAP_LO <= address < GAP_HI:
        st["stop"] = True; st["entry"] = address
        u.emu_stop()

def on_intr(u, intno, user):
    if intno != 2 and len(st["faults"]) < 10:
        st["faults"].append((intno, st["n"], u.reg_read(UC_ARM_REG_PC) & 0xFFFFFFFF))
    return True   # 自己吞掉，别让 SecondCore 停

uc.hook_add(UC_HOOK_CODE, on_code)
uc.hook_add(UC_HOOK_INTR, on_intr)
sc.reset(); uc.reg_write(UC_ARM_REG_PC, RESET); sc.pc = RESET
while st["n"] < 1_300_000 and not st["stop"]:
    r = sc.run(max_ins=100_000, timeout_s=90.0)
    if r["reason"] != "count" or r["guard"]: break

print("\n=== 首次进入 gap ===")
print("  条数(自有计数)=%d  entry=0x%08X  stop=%s  reason=%r  0x0100F3A8 执行次数=%d %r"
      % (st["n"], st["entry"] or 0, st["stop"], r["reason"],
         st["hits"]["watch"], {k: v for k, v in st["hits"].items() if k != "watch"}))
print("  非 SVC 异常（前 10 条）：%r" % (st["faults"],))

if st["stop"]:
    seq = list(ring)
    print("\n=== 进入前 16 条（含分支指令；target=capstone 解析的绝对目标）===")
    for a in seq[-16:]:
        txt, tgt = dis(uc, a)
        print("   0x%08X  %-28s target=%s" % (a, txt, ("0x%08X" % tgt) if tgt is not None else "-"))
    print("\n=== 最后 6 条的原始 4 字节（当前内存）===")
    for a in seq[-6:]:
        try: b = bytes(uc.mem_read(a, 4))
        except Exception: b = None
        print("   0x%08X  %s" % (a, b.hex() if b else "??"))

# ---- 2) code SRAM 那块的"原始来源"与当前值 ----
print("\n=== 0x0100F3A8 的两份来源对照 ===")
txt, tgt = dis(uc, WATCH)
print("  当前内存：%s   target=%s" % (txt, ("0x%08X" % tgt) if tgt is not None else "-"))
for k in range(16):
    o = 0x020D524C - BASE + k * 16
    fn, a1, a2, a3 = (u32(img, o), u32(img, o+4), u32(img, o+8), u32(img, o+12))
    if a1 <= 0x01000000 and a2 > 0 and 0x0100F3A8 >= a1 and 0x0100F3A8 < a1 + a2:
        src = fn + (0x0100F3A8 - a1)
        print("  表项 #%d：ROM 源 0x%08X 目的 0x%08X 长 0x%X -> 原始字节 %s"
              % (k, src, a1, a2, img[src-BASE: src-BASE+4].hex()))
        print("  原始反汇编：%s" % (dis(img, src)[0],))
print("\n  0x0100F3A0..0x0100F3F0 当前内存：%s" % bytes(uc.mem_read(0x0100F3A0, 0x50)).hex())
