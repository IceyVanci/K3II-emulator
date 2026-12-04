# -*- coding: utf-8 -*-
"""C-3：第二核的 SVC 0..5 到底该跳到哪？
主文档 §78 记的是「0..5 经 0x0100F800 -> 0x020B4EC4」，而 secondcore.py 现在直接跳到 0x020B4EC4。
先把 0x0100F800 那段在运行期的内容 dump 出来看它像不像分派器。
"""
import sys, os
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_MEM_WRITE
from k3ii.engine.cpu import Cpu
from k3ii.engine.secondcore import SecondCore
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)

IMG = os.path.join(here, "p0_image.bin")
data = open(IMG, "rb").read()
WIN = (0xC0000000, 0xC0010000)
cpu = Cpu(data, mode="strict", with_devices=True)
cpu.timer_enable = True
cpu._stop_reason = ""
cpu.run(entry=0x02000200, max_ins=1_000_000)
core = SecondCore(cpu); core.reset()
core.uc.mem_write(WIN[0], bytes(cpu.mu.mem_read(WIN[0], WIN[1]-WIN[0])))
for i in range(200):
    r = core.run(max_ins=2000, timeout_s=8.0)
    if r["reason"] != "count": print("停: %s" % r["reason"]); break
print("跑到约 %d 条，PC=0x%08X，SVC=%s" % (200*2000, core.pc, dict(core.svc)))
for lo, name in ((0x0100F800, "SVC 0..5 疑似分派器"), (0x0100FC40, "调用点 A"),
                 (0x01000000, "C-Core SRAM 首"), (0x020B4EC4, "SVC_DISPATCH")):
    print()
    print("== 0x%08X %s ==" % (lo, name))
    try:
        buf = bytes(core.uc.mem_read(lo, 0x60))
    except Exception as e:
        print("   读不到: %s" % e); continue
    n = 0
    for ins in md.disasm(buf, lo):
        print("   0x%08X  %-8s %s" % (ins.address, ins.mnemonic, ins.op_str)); n += 1
        if n >= 20: break
    if n == 0:
        print("   （不是代码）前 32 字节: %s" % buf[:32].hex())
