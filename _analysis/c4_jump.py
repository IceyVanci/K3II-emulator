# -*- coding: utf-8 -*-
"""C-4：精确抓住第二核跳到 DRAM 的那一条转移。"""
import sys, os, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_CODE
from k3ii.engine.cpu import Cpu
from k3ii.engine.secondcore import SecondCore
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
IMG = os.path.join(here, "p0_image.bin")
data = open(IMG, "rb").read()
WIN = (0xC0000000, 0xC0010000)
DRAM = (0x40000000, 0x40C00000)
cpu = Cpu(data, mode="strict", with_devices=True); cpu.timer_enable = True
cpu._stop_reason = ""; cpu.run(entry=0x02000200, max_ins=1_000_000)
core = SecondCore(cpu); core.reset()
core.uc.mem_write(WIN[0], bytes(cpu.mu.mem_read(WIN[0], WIN[1]-WIN[0])))
core.uc.mem_write(DRAM[0], bytes(cpu.mu.mem_read(DRAM[0], DRAM[1]-DRAM[0])))
ring = collections.deque(maxlen=4096)
def on_c(u, address, size, user): ring.append(address)
core.uc.hook_add(UC_HOOK_CODE, on_c, begin=0x00000000, end=0xFFFFFFFF)
hit = None
for step in range(1, 800):
    r = core.run(max_ins=1000, timeout_s=8.0)
    if 0x40000000 <= r["pc"] < 0x40C00000:
        hit = (step, r["pc"]); break
    if r["reason"] != "count":
        print("停因 %s pc=0x%08X" % (r["reason"], r["pc"])); break
print("跳进 DRAM: %s  约 %d 条" % (hit, (hit[0] if hit else 0)*1000))
print()
print("最后 30 条 PC:")
pcsl = list(ring)[-30:]
for pc in pcsl:
    print("   0x%08X" % pc)
print()
if pcsl:
    print("跳转前那一段附近的反汇编:")
    lo = min(p for p in pcsl if p < 0x40000000) - 0x40 if any(p < 0x40000000 for p in pcsl) else None
    if lo:
        try:
            buf = bytes(core.uc.mem_read(lo, 0xC0))
            for ins in md.disasm(buf, lo):
                print("   0x%08X  %-8s %s" % (ins.address, ins.mnemonic, ins.op_str))
        except Exception as e:
            print("   读不到: %s" % e)
print()
print("DRAM 首 64 字节（宿主拷过来的）: %s" % bytes(core.uc.mem_read(0x40000000, 64)).hex())
