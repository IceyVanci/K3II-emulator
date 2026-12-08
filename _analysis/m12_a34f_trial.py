# -*- coding: utf-8 -*-
# M12-A34f：bring_up 失败点定位（投递后显示任务有没有被唤醒）
import sys, unicorn
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, '.')
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_LR, UC_ARM_REG_SP, UC_ARM_REG_CPSR
from k3ii.ui.session import EmulatorSession
from k3ii.ui.input import InputBridge
from k3ii.host.display_bringup import DisplayBringup, PUMP
TB, ST = 0x409F8008, 0xF0
def tcb(m, slot):
    u = m.mu; b = TB + slot*ST
    g = lambda a: int.from_bytes(bytes(u.mem_read(a,1)),'little')
    return g(b+0x3B)
def trial(use_keypad):
    s = EmulatorSession().start()
    try:
        s.boot('checkpoint')
        if use_keypad:
            InputBridge(s).tap('KEY91', 2)
        m = s.machine(); u = m.mu
        b = DisplayBringup(m)
        hits = {'n': 0}
        def hook(uc, addr, size, user):
            hits['n'] += 1
        h = u.hook_add(unicorn.UC_HOOK_CODE, hook, None, PUMP, PUMP)
        before = tcb(m, 67)
        b.deliver()
        after = tcb(m, 67)
        print('keypad=%-5s TCB[67] 前=%d 后=%d  投递时 pc=%08X sp=%08X'
              % (use_keypad, before, after, u.reg_read(UC_ARM_REG_PC), u.reg_read(UC_ARM_REG_SP)))
        m.timer_enable = True; m._stop_reason = ''
        m.run(entry=u.reg_read(UC_ARM_REG_PC), max_ins=m.ins + 400_000)
        u.hook_del(h)
        print('          跑完 40 万条：pump 命中=%d  TCB[67] 末态=%d  ins=%d'
              % (hits['n'], tcb(m, 67), m.ins))
    finally:
        s.close()
trial(False)
trial(True)
