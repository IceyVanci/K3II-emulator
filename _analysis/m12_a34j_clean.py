# -*- coding: utf-8 -*-
# M12-A34j：tap 之后 ensure_clean() 能否让抓帧成功
import sys, time, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, '.')
from k3ii.ui.session import EmulatorSession
from k3ii.ui.input import InputBridge
from k3ii.ui.screen import FirmwareFrameSource
s = EmulatorSession().start()
try:
    s.boot('checkpoint')
    ib = InputBridge(s)
    r = ib.tap('KEY91', 2)
    print('tap: down_bit=%s up_bit=%s dirty=%s' % (r['down_bit'], r['up_bit'], ib.dirty))
    t = time.time()
    rec = ib.ensure_clean()
    print('ensure_clean: %s 用时 %.2f s' % (rec, time.time()-t))
    t = time.time()
    cap = FirmwareFrameSource(s, '_analysis/frame_ui_smoke.png', scale=2).capture()
    print('capture: kind=%s 用时 %.2f s' % (cap['kind'], time.time()-t))
    if cap['kind'] == 'image':
        print('  %s size=%s exists=%s' % (cap['path'], cap['size'], os.path.exists(cap['path'])))
    else:
        print('  ' + cap['lines'][0])
finally:
    s.close()
