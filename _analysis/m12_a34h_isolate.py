# -*- coding: utf-8 -*-
# M12-A34h：定位 —— 构造 KeyPad？按键？折叠？哪一个破坏 bring_up
import sys, unicorn
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, '.')
from k3ii.ui.session import EmulatorSession
from k3ii.host import keypad as kp
from k3ii.host.display_bringup import DisplayBringup, PUMP
def trial(name, make_pad, press, fold):
    s = EmulatorSession().start()
    try:
        s.boot('checkpoint')
        m = s.machine()
        if make_pad:
            pad = kp.KeyPad(m)
            if press:
                pad.press('KEY91', True)
            if fold:
                pad.collapse(2)
        hits = {'n': 0}
        h = m.mu.hook_add(unicorn.UC_HOOK_CODE, lambda uc,a,sz,us: hits.__setitem__('n', hits['n']+1), None, PUMP, PUMP)
        res = DisplayBringup(m).bring_up()
        m.mu.hook_del(h)
        print('%-28s ok=%-5s frames=%-4s pump=%d' % (name, res.get('ok'), res.get('frames'), hits['n']))
    finally:
        s.close()
trial('baseline（无 KeyPad）', False, False, False)
trial('仅构造 KeyPad', True, False, False)
trial('构造 + press', True, True, False)
trial('构造 + press + collapse', True, True, True)
