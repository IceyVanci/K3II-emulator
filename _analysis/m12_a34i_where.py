# -*- coding: utf-8 -*-
# M12-A34i：collapse 之后机器卡在哪（PC 直方图）
import sys, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, '.')
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_CPSR, UC_ARM_REG_SP
from k3ii.ui.session import EmulatorSession
from k3ii.host import keypad as kp
from k3ii.host.display_bringup import DisplayBringup, PUMP
s = EmulatorSession().start()
try:
    s.boot('checkpoint')
    m = s.machine(); u = m.mu
    pad = kp.KeyPad(m); pad.press('KEY91', True); pad.collapse(2)
    print('collapse 后 cpsr=%08X pc=%08X sp=%08X ins=%d'
          % (u.reg_read(UC_ARM_REG_CPSR), u.reg_read(UC_ARM_REG_PC), u.reg_read(UC_ARM_REG_SP), m.ins))
    DisplayBringup(m).deliver()
    pcs = collections.Counter()
    def hook(uc, addr, size, user): pcs[addr] += 1
    h = u.hook_add(2, hook)
    m.timer_enable = True; m._stop_reason = ''
    m.run(entry=u.reg_read(UC_ARM_REG_PC), max_ins=m.ins + 60_000)
    u.hook_del(h)
    print('60k 条，不同 PC=%d，前 10 热点：' % len(pcs))
    for a, n in pcs.most_common(10):
        print('   %08X  n=%d' % (a, n))
finally:
    s.close()
