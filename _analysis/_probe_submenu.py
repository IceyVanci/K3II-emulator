# -*- coding: utf-8 -*-
import sys, time, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from k3ii.ui.session import EmulatorSession
from k3ii.ui.input import InputBridge
from k3ii.ui.realscreen import RealStatusSource
t0=time.time()
s=EmulatorSession().start(); s.boot('checkpoint')
print('boot', time.time()-t0, s.boot_kind)
b=InputBridge(s)
src=RealStatusSource(pathlib.Path('_analysis/refs/probe_submenu_frame.png'))
print('start page', src.page, 'menu', src._menu)
print('KEY90', src.handle_key('KEY90'), src.page, 'layer', src._menu.layer, 'root', src._menu.root_index)
for i in range(3):
    name=['4WD','4WD','4WOK'][i]
    t=time.time(); r=b.tap_matrix(name); dt=time.time()-t
    mask=r.get('mask'); down=r.get('down'); up=r.get('up')
    print(name, 'dt=%.2f'%dt, 'mask', mask, 'down.press', down.get('press'), 'up.release', up.get('release'), 'returned', down.get('returned'), up.get('returned'), 'current', down.get('current'), up.get('current'))
    press_ok=bool(down.get('press',0)&mask); release_ok=bool(up.get('release',0)&mask)
    print('  press_ok', press_ok, 'release_ok', release_ok)
    h=src.handle_key(name) if (press_ok and release_ok) else None
    print('  handle', h, 'page', src.page, 'layer', src._menu.layer, 'root', src._menu.root_index, 'sub', src._menu.sub_index, 'notice', src._menu.notice[:60])
print('final state page', src.page, 'layer', src._menu.layer, 'sub_index', src._menu.sub_index)
s.close()