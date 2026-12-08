# -*- coding: utf-8 -*-
# M12-A34c：定位 —— 会话 worker 里 capture 失败，是 worker 还是 KeyPad 的问题
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, '.')
from k3ii.ui.session import EmulatorSession
from k3ii.ui.input import InputBridge
from k3ii.ui.screen import FirmwareFrameSource
def case(name, use_keypad):
    s = EmulatorSession().start()
    try:
        s.boot('checkpoint')
        if use_keypad:
            InputBridge(s).tap('KEY91', 2)
        src = FirmwareFrameSource(s, '_analysis/_diag_%s.png' % name, scale=2)
        cap = src.capture()
        print('%-14s keypad=%-5s kind=%s  %s' % (name, use_keypad, cap['kind'],
              (cap.get('lines') or [''])[0][:50] if cap['kind']=='text' else cap.get('size')))
    finally:
        s.close()
case('nokeypad', False)
case('withkeypad', True)
