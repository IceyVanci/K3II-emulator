# -*- coding: utf-8 -*-
"""R02 / TASK-LAYOUT 诊断：为什么在 P-cold 下直调 draw_string 回不到返桩。"""
import os, sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
for p in (ROOT, HERE):
    if p not in sys.path: sys.path.insert(0, p)
import profiles
from k3ii.host.fwtext import FirmwareText, DRAW_STRING
from unicorn import UcError, UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_SP, UC_ARM_REG_R0

name = sys.argv[1] if len(sys.argv) > 1 else "P-cold"
cpu, prof = profiles.build(name)
ft = FirmwareText(cpu, stride=320, size=0x40000)
uc = ft.uc
dest = ft.base + ft.buf_off
saddr = ft.base + ft.text_off
sp = ft.base + ft.stk_off
uc.mem_write(dest, b"\x00" * (320 * 48 * 2 * 4))
uc.mem_write(saddr, b"A\x00")
uc.mem_write(sp, struct.pack("<5I", dest, 320, 0, 7, 0))
print("profile=%s  ins=%d  mode=%s  scratch base=0x%08X" % (name, cpu.ins, prof, ft.base))
# 手动直调，带全指令钩子看走到哪
stub = ft.base + ft.stub_off
uc.mem_write(stub, b"\xFE\xFF\xFF\xEA")
seen = {"n": 0, "last": None, "hit": False, "err": None}
def on_code(uc_, addr, size, user):
    seen["n"] += 1
    seen["last"] = addr
    if addr == stub:
        seen["hit"] = True
        uc_.emu_stop()
h = uc.hook_add(UC_HOOK_CODE, on_code)
try:
    uc.ctl_flush_tb()
except Exception as e:
    print("ctl_flush_tb:", e)
uc.reg_write(UC_ARM_REG_PC, DRAW_STRING)
uc.reg_write(UC_ARM_REG_SP, sp)
uc.reg_write(UC_ARM_REG_R0, dest)
# 直接 bl 语义：设 lr
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3
uc.reg_write(UC_ARM_REG_LR, stub)
uc.reg_write(UC_ARM_REG_R1, saddr)
uc.reg_write(UC_ARM_REG_R2, 0)
uc.reg_write(UC_ARM_REG_R3, 0)
try:
    uc.emu_start(DRAW_STRING, stub, count=2_000_000)
except UcError as e:
    seen["err"] = repr(e)
uc.hook_del(h)
print("执行指令数=%d  hit_stub=%s  最后PC=0x%08X  err=%s" %
      (seen["n"], seen["hit"], seen["last"] if seen["last"] else 0, seen["err"]))
print("R0=0x%08X  PC=0x%08X  SP=0x%08X" % (uc.reg_read(UC_ARM_REG_R0), uc.reg_read(UC_ARM_REG_PC), uc.reg_read(UC_ARM_REG_SP)))
buf = bytes(uc.mem_read(dest, 320*48*4))
nz = sum(1 for i in range(0, len(buf), 4) if buf[i:i+4] != b"\x00\x00\x00\x00")
print("非零像素=%d" % nz)
