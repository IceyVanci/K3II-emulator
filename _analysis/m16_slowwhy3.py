
# -*- coding: utf-8 -*-
"""m16_slowwhy3 —— 推进之后，叶子函数调用跑到哪里去了（记录前 40 个 PC + 是否到返桩）。"""
import os, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
os.chdir(ROOT); sys.path.insert(0, ROOT)
import unicorn, profiles
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_LR, UC_ARM_REG_SP, UC_ARM_REG_CPSR
from k3ii.host.fwtext import FirmwareText

DIV=0x02712C44
def trace(machine, tag, limit=200_000):
    ft=FirmwareText(machine, stride=384, size=0x80000)
    uc=machine.mu
    stub=ft.base+ft.stub_off
    seq=[]; state={"hit":False}
    def cb(u, addr, size, user):
        if len(seq)<40: seq.append(addr)
        if addr==stub: state["hit"]=True; u.emu_stop()
    h=uc.hook_add(unicorn.UC_HOOK_CODE, cb)
    uc.mem_write(stub, b"\xFE\xFF\xFF\xEA")
    saved=[uc.reg_read(r) for r in (UC_ARM_REG_PC,UC_ARM_REG_LR,UC_ARM_REG_SP,UC_ARM_REG_CPSR)]
    uc.reg_write(UC_ARM_REG_CPSR, (saved[3] & ~0x1F) | 0x13 | 0xC0)
    uc.reg_write(UC_ARM_REG_LR, stub)
    uc.reg_write(UC_ARM_REG_SP, ft.base+ft.stk_off)
    i0=machine.ins
    machine.run(entry=DIV, max_ins=machine.ins+limit)
    for r,v in zip((UC_ARM_REG_PC,UC_ARM_REG_LR,UC_ARM_REG_SP,UC_ARM_REG_CPSR), saved): uc.reg_write(r,v)
    uc.hook_del(h)
    print("%s：执行 %d 条，到返桩=%s，stub=0x%08X" % (tag, machine.ins-i0, state["hit"], stub))
    print("   前 12 个 PC：", " ".join("0x%08X"%a for a in seq[:12]))
    print("   末段 PC：", " ".join("0x%08X"%a for a in seq[-6:]))

cpu,_=profiles.build("P-resume")
trace(cpu, "boot 后")
cpu._stop_reason=""
cpu.resume(cpu.ins + 25_000)
trace(cpu, "推进后")
