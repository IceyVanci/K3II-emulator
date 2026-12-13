# -*- coding: utf-8 -*-
"""M26d：0x0100F3A8 >>> b 0x3C 之后到底发生什么（低端 16KB 在调用当刻是否可执行）。"""
import os, struct, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, ROOT)
from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE, UC_HOOK_MEM_READ, UC_HOOK_INTR
from unicorn.arm_const import *
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
from k3ii.engine.cpu import Cpu
from k3ii.engine import secondcore as SC2

IMG = os.path.join(HERE, "p0_image.bin"); img = open(IMG, "rb").read()
BASE = 0x02000000; RESET, HANDOFF, SPIN_LD = 0x02000200, 0xC0001FFC, 0x02000424
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
THUNK = 0x0100F3A8

host = Cpu(img); host.timer_enable = False
got = {"v": None}
def on_w0(u, a, address, size, value, user):
    if address <= HANDOFF < address + size and value: got["v"] = value & 0xFFFFFFFF
hh = host.mu.hook_add(UC_HOOK_MEM_WRITE, on_w0)
host.run(entry=RESET, max_ins=700_000); host.mu.hook_del(hh)

sc = SC2.SecondCore(host, entry=RESET, sp=0xC0008000, svc_entry="lr_pc")
uc = sc.uc
st = {"n": 0, "spin": 0, "del": False, "at_thunk": None,
      "low_writes": 0, "low_first": None, "low_last": None,
      "faults": [], "tail": [], "after": 0}

def on_w(u, access, address, size, value, user):
    if address < 0x3DC0:
        st["low_writes"] += 1
        if st["low_first"] is None: st["low_first"] = (st["n"], address)
        st["low_last"] = (st["n"], address, value)

def on_code(u, address, size, user):
    st["n"] += 1
    if address == SPIN_LD:
        st["spin"] += 1
        if not st["del"] and st["spin"] >= 2:
            u.mem_write(HANDOFF, got["v"].to_bytes(4, "little")); st["del"] = True
    if st["at_thunk"] is None and address == THUNK:
        st["at_thunk"] = st["n"]
        w = struct.unpack("<I", bytes(u.mem_read(THUNK, 4)))[0]
        imm = w & 0xFFFFFF
        if imm & 0x800000: imm -= 0x1000000
        tgt = (THUNK + 8 + (imm << 2)) & 0xFFFFFFFF
        print("=== 调用 0x0100F3A8 当刻（第 %d 条）===" % st["n"])
        print("  指令 %08X -> 目标 0x%08X" % (w, tgt))
        print("  LR=0x%08X SP=0x%08X CPSR=0x%08X"
              % (uc.reg_read(UC_ARM_REG_LR) & 0xFFFFFFFF, uc.reg_read(UC_ARM_REG_SP) & 0xFFFFFFFF,
                 uc.reg_read(UC_ARM_REG_CPSR) & 0xFFFFFFFF))
        print("  低端写次数(至此刻)=%d  首次=%r  最近=%r"
              % (st["low_writes"], st["low_first"], st["low_last"]))
        cov = [(b, e) for b, e, p in u.mem_regions() if b <= tgt < e + 1]
        print("  覆盖 0x%08X 的映射：%r" % (tgt, [("0x%08X-0x%08X" % (b, e)) for b, e in cov]))
        try:
            print("  0x%08X 处 8 字节：%s" % (tgt, bytes(u.mem_read(tgt, 8)).hex()))
        except Exception as exc:
            print("  读 0x%08X 失败：%r" % (tgt, exc))
    if st["at_thunk"] is not None and st["after"] < 8:
        st["after"] += 1
        st["tail"].append(address)
        if st["after"] >= 8:
            u.emu_stop()

def on_intr(u, intno, user):
    if len(st["faults"]) < 6:
        st["faults"].append((intno, st["n"], u.reg_read(UC_ARM_REG_PC) & 0xFFFFFFFF))
    return True

uc.hook_add(UC_HOOK_CODE, on_code)
uc.hook_add(UC_HOOK_MEM_WRITE, on_w)
uc.hook_add(UC_HOOK_INTR, on_intr)
sc.reset(); uc.reg_write(UC_ARM_REG_PC, RESET); sc.pc = RESET
while st["n"] < 1_300_000 and st["after"] < 8:
    r = sc.run(max_ins=100_000, timeout_s=90.0)
    if r["reason"] != "count" or r["guard"]: break

print("\n=== 结束 ===")
print("  总条数=%d  低端写次数=%d  首写=%r  末写=%r" % (st["n"], st["low_writes"], st["low_first"], st["low_last"]))
print("  异常=%r" % (st["faults"],))
print("  thunk 之后执行的 PC：%r" % ([hex(a) for a in st["tail"]],))
print("  结束 PC=0x%08X" % (uc.reg_read(UC_ARM_REG_PC) & 0xFFFFFFFF))
print("  skips=%d  已知异常=%r" % (sc.skips, getattr(sc, "unknown_intr", None)))

# 直接微测：在同一个实例里手工调 0x3C
print("\n=== 微测：同一实例里直接执行 0x3C ===")
uc2 = uc
SPIN = 0x0D000FF0
uc2.mem_write(SPIN, (0xEAFFFFFE).to_bytes(4, "little"))
done = {"ok": False, "pc": []}
def h2(u, address, size, user):
    done["pc"].append(address)
    if address == SPIN: done["ok"] = True; u.emu_stop()
    if len(done["pc"]) > 12: u.emu_stop()
h = uc2.hook_add(UC_HOOK_CODE, h2)
cpsr0, lr0, sp0 = uc2.reg_read(UC_ARM_REG_CPSR), uc2.reg_read(UC_ARM_REG_LR), uc2.reg_read(UC_ARM_REG_SP)
uc2.reg_write(UC_ARM_REG_CPSR, 0x13 | 0xC0)
uc2.reg_write(UC_ARM_REG_SP, 0x40032E00)
uc2.reg_write(UC_ARM_REG_LR, SPIN)
try:
    uc2.emu_start(0x3C, 0, timeout=5_000_000, count=60)
except Exception as exc:
    print("  emu_start 异常：%r" % (exc,))
uc2.hook_del(h)
print("  走到 %r（ok=%s）" % ([hex(a) for a in done["pc"]], done["ok"]))
uc2.reg_write(UC_ARM_REG_CPSR, cpsr0); uc2.reg_write(UC_ARM_REG_LR, lr0); uc2.reg_write(UC_ARM_REG_SP, sp0)
