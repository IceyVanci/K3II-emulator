
# -*- coding: utf-8 -*-
"""A-4：A9 侧会不会读按键寄存器 0xD000200C？

如果 A9 的 0xB0 驱动读的就是这个寄存器，那么「注入按键 = 给这个寄存器上电平」就够了，
不需要走 C-Core。这是把 A 线闭环的最后一问。
"""
import sys, os, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(here))
from unicorn import UC_HOOK_MEM_READ
from unicorn.arm_const import UC_ARM_REG_PC
from k3ii.engine import snapshot as S
from k3ii.host.keypad import KeyPad

IMG = os.path.join(here, "p0_image.bin"); SNAP = os.path.join(os.path.dirname(here), "_checkpoints", "boot.k3s")
WATCHED = [(0xD0002004, 0x08, "矩阵组0选通"), (0xD000200C, 0x10, "S1 半按"),
           (0xD0002044, 0x80, "0x91"), (0xD0002054, 0x01, "AF"), (0xD0002054, 0x02, "S2")]

def run(inject, set_s1, budget=300_000):
    cpu, _ = S.restore(open(IMG,"rb").read(), S.read(SNAP), mode="strict", with_devices=True)
    uc = cpu.mu
    pad = KeyPad(cpu)
    if set_s1:
        pad.set_resource(0x42, 1)
    hits = collections.Counter()
    pc_of = collections.defaultdict(set)
    def hook(u, access, address, size, value, user):
        if 0xD0002000 <= address < 0xD0002100:
            hits[address] += 1
            if len(pc_of[address]) < 12:
                pc_of[address].add(u.reg_read(UC_ARM_REG_PC))
    uc.hook_add(UC_HOOK_MEM_READ, hook)
    cpu._stop_reason = ""
    pc0 = uc.reg_read(UC_ARM_REG_PC)
    taken0 = cpu.irqs_taken
    if inject:
        cpu.irqs_raised += 1
        cpu._ic_pending(0xB0)
    r = cpu.run(entry=pc0, max_ins=cpu.ins + budget)
    return cpu, uc, hits, pc_of, cpu.irqs_taken - taken0, r.get("stop_reason")

print("=== 对照组：不注入 ===")
c0, u0, h0, p0, t0, s0 = run(False, False, 200_000)
print("  stop=%s 取走=%d 读到 GPIO 区 %d 个偏移" % (s0, t0, len(h0)))
for a in sorted(h0):
    print("    0x%08X x%-6d 读它的 PC: %s" % (a, h0[a], " ".join("%08X" % p for p in sorted(p0[a]))))
print()
print("=== 实验组：S1 置 1 + 注入 0xB0 ===")
c1, u1, h1, p1, t1, s1 = run(True, True, 300_000)
print("  stop=%s 取走=%d 读到 GPIO 区 %d 个偏移" % (s1, t1, len(h1)))
for a in sorted(h1):
    print("    0x%08X x%-6d 读它的 PC: %s" % (a, h1[a], " ".join("%08X" % p for p in sorted(p1[a]))))
print()
print("=== 实验组比对照组多读的偏移 ===")
extra = set(h1) - set(h0)
print("  %s" % (" ".join("0x%08X" % a for a in sorted(extra)) or "无"))
for addr, mask, name in WATCHED:
    print("  %-12s 0x%08X mask 0x%02X : 对照 %d 次 / 实验 %d 次"
          % (name, addr, mask, h0.get(addr, 0), h1.get(addr, 0)))
