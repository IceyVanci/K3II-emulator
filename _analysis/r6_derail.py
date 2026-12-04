# -*- coding: utf-8 -*-
"""R-6：第二核跑飞到 0xE12FFF2C 的那一条，从哪来？"""
import sys, os, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_PC
from k3ii.engine.cpu import Cpu
from k3ii.engine.secondcore import SecondCore
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)

IMG = os.path.join(here, "p0_image.bin")
data = open(IMG, "rb").read()
WIN = (0xC0000000, 0xC0010000); DRAM = (0x40000000, 0x40C00000)
cpu = Cpu(data, mode="strict", with_devices=True); cpu.timer_enable = True
cpu._stop_reason = ""; cpu.run(entry=0x02000200, max_ins=1_000_000)
core = SecondCore(cpu); core.reset()
core.uc.mem_write(WIN[0], bytes(cpu.mu.mem_read(WIN[0], WIN[1]-WIN[0])))
core.uc.mem_write(DRAM[0], bytes(cpu.mu.mem_read(DRAM[0], DRAM[1]-DRAM[0])))
ring = collections.deque(maxlen=20000)
def on_c(u, address, size, user):
    ring.append(address)
core.uc.hook_add(UC_HOOK_CODE, on_c, begin=0, end=0xFFFFFFFF)
bad = None
for step in range(1, 400):
    r = core.run(max_ins=20_000, timeout_s=10.0)
    if r["reason"] != "count":
        bad = (step, r["pc"], r["reason"], r["guard"], dict(core.svc)); break
print("异常: %s" % (bad,))
if bad:
    seq = list(ring)
    print("最后 40 条 PC:")
    for p in seq[-40:]:
        print("   0x%08X" % p)
    # 找最后一条「不在 0x40000000+ 也不在 0x020xxxxx」的转移之前的指令
    prev = None
    print()
    print("找异常跳转（前一条与后一条差 > 0x1000 的位置）:")
    n = 0
    for i in range(1, len(seq)):
        a, b = seq[i-1], seq[i]
        if b != a + 4 and abs(b - a) > 0x1000:
            print("   ... 0x%08X -> 0x%08X" % (a, b)); n += 1
            if n > 12: break
    # 反汇编异常点附近
    src = seq[-2] if len(seq) > 1 else None
    if src:
        lo = src - 0x40
        print()
        print("跳转来源附近 0x%08X:" % lo)
        off = lo - 0x02000000
        if 0 <= off < len(data) - 0x80:
            for ins in md.disasm(data[off:off+0xA0], lo):
                mark = "  <<< 最后一条" if ins.address == src else ""
                print("   0x%08X  %-8s %s%s" % (ins.address, ins.mnemonic, ins.op_str, mark))
        else:
            print("   源地址不在镜像里: 0x%08X" % src)
