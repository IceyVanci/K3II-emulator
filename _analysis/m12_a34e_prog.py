# -*- coding: utf-8 -*-
# M12-A34e：tap 之后机器是否还能正常推进？打印 CPSR/PC/SP/ticks
import sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, '.')
from unicorn.arm_const import UC_ARM_REG_CPSR, UC_ARM_REG_PC, UC_ARM_REG_SP
from k3ii.ui.session import EmulatorSession
from k3ii.ui.input import InputBridge
def snap(m, tag):
    u = m.mu
    print('%s ins=%s ticks=%s cpsr=%08X pc=%08X sp=%08X stop=%r wfi=%s' % (
        tag, m.ins, m.timer_ticks, u.reg_read(UC_ARM_REG_CPSR), u.reg_read(UC_ARM_REG_PC),
        u.reg_read(UC_ARM_REG_SP), m._stop_reason, getattr(m, '_wfi_resume', None)))
s = EmulatorSession().start()
try:
    s.boot('checkpoint')
    m = s.machine()
    snap(m, 'boot 后 ');
    r = s.run(200_000);
    snap(m, 'run200k无按键')
    InputBridge(s).tap('KEY91', 2)
    snap(m, 'tap 后 ')
    r = s.run(200_000)
    snap(m, 'run200k有按键')
finally:
    s.close()
