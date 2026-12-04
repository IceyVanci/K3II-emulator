# -*- coding: utf-8 -*-
"""C-5：跑到 41 万条前停住，再逐条记录，抓住跳进 DRAM 的那一条。"""
import sys, os, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_LR, UC_ARM_REG_SP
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
# 先粗跑到 40 万条
for _ in range(200):
    r = core.run(max_ins=2000, timeout_s=8.0)
    if r["reason"] != "count": break
print("粗跑后 PC=0x%08X svc=%s" % (core.pc, dict(core.svc)))
rec = []
prev = [None]
def on_c(u, address, size, user):
    if 0x40000000 <= address < 0x40C00000:
        if prev[0] is not None:
            rec.append((prev[0], address,
                        u.reg_read(UC_ARM_REG_R0), u.reg_read(UC_ARM_REG_R1),
                        u.reg_read(UC_ARM_REG_R2), u.reg_read(UC_ARM_REG_LR),
                        u.reg_read(UC_ARM_REG_SP)))
        u.emu_stop(); return
    prev[0] = address
h = core.uc.hook_add(UC_HOOK_CODE, on_c, begin=0x00000000, end=0xFFFFFFFF)
r = core.run(max_ins=200_000, timeout_s=30.0)
core.uc.hook_del(h)
print("细跑后 PC=0x%08X reason=%s" % (r["pc"], r["reason"]))
if rec:
    last, target, r0, r1, r2, lr, sp = rec[0]
    print()
    print("跳转: 0x%08X -> 0x%08X   r0=0x%08X r1=0x%08X r2=0x%08X lr=0x%08X sp=0x%08X"
          % (last, target, r0, r1, r2, lr, sp))
    lo = last - 0x30
    try:
        buf = bytes(core.uc.mem_read(lo, 0x50))
        print()
        for ins in md.disasm(buf, lo):
            mark = "   <<< 跳转" if ins.address == last else ""
            print("   0x%08X  %-8s %s%s" % (ins.address, ins.mnemonic, ins.op_str, mark))
    except Exception as e:
        print("读不到 0x%08X: %s" % (lo, e))
else:
    print("没抓到跳转（可能已停在 DRAM 里或未到）")
