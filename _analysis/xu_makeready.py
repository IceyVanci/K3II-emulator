# -*- coding: utf-8 -*-
"""X-25：直接调固件的 make_ready(0x0213F008) 到底会走到哪 —— 逐条抓 500 条。"""
import sys, os, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_CPSR
from k3ii.engine import snapshot as S

IMG = os.path.join(here, "p0_image.bin"); SNAP = os.path.join(root, "_checkpoints", "boot.k3s")
TB, ST = 0x409F8008, 0xF0
MAKE_READY = 0x0213F008
SENT = 0x3F7FF000
data = open(IMG, "rb").read()
cpu, _ = S.restore(data, S.read(SNAP), mode="strict", with_devices=True)
mu = cpu.mu
t = TB + 66*ST
print("槽66 TCB=0x%08X 状态=0x%02X" % (t, int.from_bytes(bytes(mu.mem_read(t+0x3B,1)),"little")))
# 在陷阱页放一条死循环，避免跑到垃圾
mu.mem_write(SENT, (0xEAFFFFFE).to_bytes(4, "little"))
regs = {}
for r in list(range(0,13)) + [13,14]:
    regs[r] = mu.reg_read(r)
cpsr0 = mu.reg_read(UC_ARM_REG_CPSR)
print("进入前 CPSR=0x%08X SP=0x%08X LR=0x%08X" % (cpsr0, mu.reg_read(UC_ARM_REG_SP), mu.reg_read(UC_ARM_REG_LR)))
mu.reg_write(UC_ARM_REG_LR, SENT)
mu.reg_write(13, t)
try: mu.reg_write(0, t)
except Exception: pass
trace = []
def on_c(u, address, size, user):
    if len(trace) < 600:
        trace.append((cpu.ins, address, u.reg_read(UC_ARM_REG_SP), u.reg_read(UC_ARM_REG_LR)))
    if address == SENT:
        u.emu_stop()
        trace.append((-1, 0xDEAD, 0, 0))
h = mu.hook_add(UC_HOOK_CODE, on_c, begin=0x02000000, end=0x03000000)
cpu._stop_reason = ""
cpu.run(entry=MAKE_READY, max_ins=cpu.ins + 3000)
mu.hook_del(h)
print("跑了 %d 条 停止=%s PC=0x%08X" % (cpu.ins, cpu._stop_reason, mu.reg_read(UC_ARM_REG_PC)))
print()
prev = None
for ins, pc, sp, lr in trace:
    if pc == 0xDEAD:
        print("   ** 回到陷阱：make_ready 正常返回 **"); break
    mark = "" if (prev is not None and pc == prev + 4) else "  <-"
    prev = pc
    print("   %-8d pc=0x%08X sp=0x%08X lr=0x%08X%s" % (ins, pc, sp, lr, mark))
print()
print("槽66 状态现在 = 0x%02X" % int.from_bytes(bytes(mu.mem_read(t+0x3B,1)),"little"))
