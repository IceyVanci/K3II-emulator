# -*- coding: utf-8 -*-
"""M27c：418,334 那一刻的 TTBR 到底是谁 + User 模式是谁切进去的。"""
import collections, os, struct, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, ROOT)
from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE
from unicorn.arm_const import *
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
from k3ii.engine.cpu import Cpu
from k3ii.engine import secondcore as SC2
IMGB = os.path.join(HERE, "p0_image.bin"); img = open(IMGB, "rb").read()
BASE = 0x02000000; RESET, HANDOFF, SPIN_LD = 0x02000200, 0xC0001FFC, 0x02000424
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
TTBR_SITES = {0x020B4CD0: 0, 0x021518E4: 0, 0x02151914: 2, 0x02151A64: 14, 0x022F75A8: 0}
THUNK = 0x0100F3A8

host = Cpu(img); host.timer_enable = False
got = {"v": None}
def onw(u, a, address, size, value, user):
    if address <= HANDOFF < address + size and value: got["v"] = value & 0xFFFFFFFF
hh = host.mu.hook_add(UC_HOOK_MEM_WRITE, onw)
host.run(entry=RESET, max_ins=700_000); host.mu.hook_del(hh)

host2 = Cpu(img); host2.timer_enable = False
sc = SC2.SecondCore(host2, entry=RESET, sp=0xC0008000, svc_entry="lr_pc")
uc = sc.uc
st = {"n": 0, "spin": 0, "del": False, "ttbr": [], "mode_tr": [],
      "last_mode": None, "last_pc": None, "thunk": None}
def dis(addr):
    try: b = bytes(uc.mem_read(addr, 4))
    except Exception: return "??"
    for i in md.disasm(b, addr):
        return "%s %s" % (i.mnemonic, i.op_str)
    return b.hex()
def onc(u, address, size, user):
    st["n"] += 1
    if address == SPIN_LD:
        st["spin"] += 1
        if not st["del"] and st["spin"] >= 2:
            u.mem_write(HANDOFF, got["v"].to_bytes(4, "little")); st["del"] = True
    if address in TTBR_SITES:
        st["ttbr"].append((st["n"], address, u.reg_read(UC_ARM_REG_R0 + TTBR_SITES[address]) & 0xFFFFFFFF))
    cpsr = u.reg_read(UC_ARM_REG_CPSR) & 0xFFFFFFFF
    mode = cpsr & 0x1F
    if st["last_mode"] is not None and mode != st["last_mode"]:
        if len(st["mode_tr"]) < 40:
            st["mode_tr"].append((st["n"], st["last_pc"], st["last_mode"], mode))
    st["last_mode"] = mode
    st["last_pc"] = address
    if address == THUNK and st["thunk"] is None:
        st["thunk"] = st["n"]
h = uc.hook_add(UC_HOOK_CODE, onc)
sc.reset(); uc.reg_write(UC_ARM_REG_PC, RESET); sc.pc = RESET
while st["n"] < 420_000:
    r = sc.run(max_ins=min(50_000, 420_000 - st["n"]), timeout_s=120.0)
    if r["reason"] != "count" or r["guard"]: break
uc.hook_del(h)
print("条数=%d  thunk=%r  CPSR=0x%08X  mode=0x%02X"
      % (st["n"], st["thunk"], uc.reg_read(UC_ARM_REG_CPSR) & 0xFFFFFFFF,
         (uc.reg_read(UC_ARM_REG_CPSR) & 0x1F)))
print("\n=== 执行到的 TTBR 写 ===")
for n, a, v in st["ttbr"]:
    print("   @%-7d 0x%08X  写入 0x%08X" % (n, a, v))
print("\n=== 模式切换（前 40 次，'由哪条指令触发'= 切换前最后执行的 PC）===")
for n, pc, m0, m1 in st["mode_tr"]:
    print("   @%-7d 0x%02X -> 0x%02X   触发指令 0x%08X  %s"
          % (n, m0, m1, pc or 0, dis(pc) if pc else "-"))

print("\n=== 用当前 TTBR 再解一次 VA 0x3C ===")
ttbr = st["ttbr"][-1][2] if st["ttbr"] else None
print("   最近一次 TTBR 写值 = %r" % (ttbr,))
if ttbr:
    def rd(a):
        try: return struct.unpack("<I", bytes(uc.mem_read(a, 4)))[0]
        except Exception: return None
    l1 = ttbr & 0xFFFFC000
    d1 = rd(l1 + ((0x3C >> 20) * 4))
    print("   L1[0] = %r（VA 0x0-0xFFFFF）" % (d1,))
    if d1 is not None:
        print("   AP=0b%s XN(bit4)=%d section=%s"
              % (bin((d1 >> 10) & 3)[2:], (d1 >> 4) & 1, (d1 & 3) == 2))
