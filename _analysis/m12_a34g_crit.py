# -*- coding: utf-8 -*-
# M12-A34g：假设验证 —— 让折叠跑到底（执行 exit_critical）后，pump 能不能到
import sys, unicorn
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, '.')
from unicorn.arm_const import UC_ARM_REG_PC
from k3ii.ui.session import EmulatorSession
from k3ii.host import keypad as kp
from k3ii.host.display_bringup import DisplayBringup, PUMP
def trial(stop_at_send):
    s = EmulatorSession().start()
    try:
        s.boot('checkpoint')
        m = s.machine()
        pad = kp.KeyPad(m)
        pad.press('KEY91', True)
        stops = (kp.COLLAPSE_SEND,) if stop_at_send else ()
        out = pad._invoke(kp.COLLAPSE_MODE2, (), limit=20_000, r4=kp.OBJ, stop_pcs=stops)
        print('stop_at_send=%-5s ok=%s stop_at=%s status5=%02X'
              % (stop_at_send, out['ok'], out['stop_at'] and '%08X'%out['stop_at'], pad.status()[5]))
        b = DisplayBringup(m)
        hits = {'n': 0}
        h = m.mu.hook_add(unicorn.UC_HOOK_CODE, lambda uc,a,sz,us: hits.__setitem__('n', hits['n']+1), None, PUMP, PUMP)
        res = b.bring_up()
        m.mu.hook_del(h)
        print('           bring_up ok=%s frames=%s pump=%d' % (res.get('ok'), res.get('frames'), hits['n']))
    finally:
        s.close()
trial(True)
trial(False)
