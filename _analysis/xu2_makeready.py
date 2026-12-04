# -*- coding: utf-8 -*-
"""X-25b：make_ready 调用追踪（修正：陷阱放到已映射的 DRAM 页；参数放 r0）。"""
import sys, os
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_CPSR
from k3ii.engine import snapshot as S

IMG = os.path.join(here, "p0_image.bin"); SNAP = os.path.join(root, "_checkpoints", "boot.k3s")
TB, ST = 0x409F8008, 0xF0
MAKE_READY = 0x0213F008
SENT = 0x40BFF000
data = open(IMG, "rb").read()
cpu, _ = S.restore(data, S.read(SNAP), mode="strict", with_devices=True)
mu = cpu.mu
t = TB + 66*ST
mu.mem_write(SENT, (0xEAFFFFFE).to_bytes(4, "little"))
print("槽66 TCB=0x%08X 状态=0x%02X  陷阱@0x%08X" % (t, int.from_bytes(bytes(mu.mem_read(t+0x3B,1)),"little"), SENT))
mu.reg_write(UC_ARM_REG_LR, SENT)
mu.reg_write(0, t)
trace = []
hit = [False]
def on_c(u, address, size, user):
    if len(trace) < 700:
        trace.append((cpu.ins, address, u.reg_read(UC_ARM_REG_SP)))
    if address == SENT:
        hit[0] = True
        u.emu_stop()
h = mu.hook_add(UC_HOOK_CODE, on_c, begin=0x02000000, end=0x03000000)
cpu._stop_reason = ""
cpu.run(entry=MAKE_READY, max_ins=cpu.ins + 3000)
mu.hook_del(h)
print("跑了 %d 条 停止=%s PC=0x%08X 回到陷阱=%s" % (cpu.ins, cpu._stop_reason, mu.reg_read(UC_ARM_REG_PC), hit[0]))
prev = None
for ins, pc, sp in trace[:400]:
    mark = "" if (prev is not None and pc == prev + 4) else "  <-"
    prev = pc
    print("   %-8d pc=0x%08X sp=0x%08X%s" % (ins, pc, sp, mark))
print("槽66 状态现在 = 0x%02X" % int.from_bytes(bytes(mu.mem_read(t+0x3B,1)),"little"))
