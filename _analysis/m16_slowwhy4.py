
# -*- coding: utf-8 -*-
"""m16_slowwhy4 —— 二分：是「关定时器」还是「清挂起 IRQ」让区间/全钩子失效？"""
import os, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
os.chdir(ROOT); sys.path.insert(0, ROOT)
import unicorn, profiles
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_LR, UC_ARM_REG_SP, UC_ARM_REG_CPSR, UC_ARM_REG_R0, UC_ARM_REG_R1
from k3ii.host.fwtext import FirmwareText

DIV=0x02712C44
def call(machine, tag, disable_timer, clear_irq):
    ft=FirmwareText(machine, stride=384, size=0x80000)
    uc=machine.mu
    stub=ft.base+ft.stub_off
    uc.mem_write(stub, b"\xFE\xFF\xFF\xEA")
    state={"hit":False}
    def cb(u, addr, size, user):
        if addr==stub: state["hit"]=True; u.emu_stop()
    h=uc.hook_add(unicorn.UC_HOOK_CODE, cb)
    saved=[uc.reg_read(r) for r in (UC_ARM_REG_PC,UC_ARM_REG_LR,UC_ARM_REG_SP,UC_ARM_REG_CPSR,UC_ARM_REG_R0,UC_ARM_REG_R1)]
    t0=machine.timer_enable
    if disable_timer: machine.timer_enable=False
    if clear_irq:
        machine._pending_irq=None; machine._irq_due=False; machine._due_irq=None; machine._wfi_resume=None
    uc.reg_write(UC_ARM_REG_CPSR, (saved[3] & ~0x1F) | 0x13 | 0xC0)
    uc.reg_write(UC_ARM_REG_LR, stub); uc.reg_write(UC_ARM_REG_SP, ft.base+ft.stk_off)
    uc.reg_write(UC_ARM_REG_R0, 100); uc.reg_write(UC_ARM_REG_R1, 7)
    i0=machine.ins
    machine.run(entry=DIV, max_ins=machine.ins+200_000)
    for r,v in zip((UC_ARM_REG_PC,UC_ARM_REG_LR,UC_ARM_REG_SP,UC_ARM_REG_CPSR,UC_ARM_REG_R0,UC_ARM_REG_R1), saved): uc.reg_write(r,v)
    machine.timer_enable=t0
    uc.hook_del(h)
    print("%-42s 执行 %7d 条 到返桩=%s" % (tag, machine.ins-i0, state["hit"]))

for label, dt, ci in (("只设 CPSR/LR/SP/R0R1", False, False),
                      ("+ 关定时器", True, False),
                      ("+ 清挂起 IRQ", False, True),
                      ("+ 两者都做", True, True)):
    cpu,_=profiles.build("P-resume")
    cpu._stop_reason=""
    cpu.resume(cpu.ins + 25_000)
    call(cpu, "推进后 · " + label, dt, ci)
