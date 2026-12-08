# -*- coding: utf-8 -*-
# M12-A34：A3/A4 真实机器冒烟（按键折叠 + 固件帧抓取）
import sys, os, time
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, '.')
from k3ii.ui.session import EmulatorSession
from k3ii.ui.input import InputBridge
from k3ii.ui.screen import FirmwareFrameSource, StatePanelSource
t0 = time.time()
s = EmulatorSession().start()
try:
    st = s.boot('checkpoint')
    print('boot: ins=%s ticks=%s (%.1f s)' % (st['ins'], st['ticks'], time.time()-t0))
    ib = InputBridge(s)
    print('按键表: %s' % ib.keys())
    t = time.time()
    r = ib.tap('KEY91', 2)
    print('tap(KEY91) 用时 %.2f s  down_bit=%s up_bit=%s  presses=%d folds=%d'
          % (time.time()-t, r['down_bit'], r['up_bit'], ib.presses, ib.folds))
    t = time.time()
    st2 = ib.status()
    print('status 用时 %.2f s  bits=%s' % (time.time()-t, st2['bits']))
    png = '_analysis/frame_ui_smoke.png'
    src = FirmwareFrameSource(s, png, scale=2)
    t = time.time()
    cap = src.capture()
    print('capture 用时 %.2f s  kind=%s' % (time.time()-t, cap['kind']))
    if cap['kind'] == 'image':
        print('  图片 %s  size=%s  exists=%s' % (cap['path'], cap['size'], os.path.exists(cap['path'])))
    else:
        print('  降级为文字面板: %s' % cap['lines'][0])
    ps = StatePanelSource(s).capture()
    print('状态面板首行: %s' % ps['lines'][0])
finally:
    s.close()
print('总用时 %.1f s' % (time.time()-t0))
