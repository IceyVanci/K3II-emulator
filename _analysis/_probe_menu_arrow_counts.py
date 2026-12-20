# -*- coding: utf-8 -*-
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from k3ii.ui import hostmenu as H
tot=0; arrows=0; rows=0
for code in H.MENU_TAB_ORDER:
    tabs = H.MENU_TABS[code]['items']
    ar=[(i,it['label'], 'submenu' if it.get('submenu') else 'children') for i,it in enumerate(tabs) if it.get('submenu') or it.get('children')]
    rows+=len(tabs); arrows+=len(ar)
    print(code, len(tabs), 'arrow', len(ar), [a[1] for a in ar])
print('total top rows', rows, 'arrow rows', arrows)
print('child rows', sum(len(it.get('children') or ()) for c in H.MENU_TAB_ORDER for it in H.MENU_TABS[c]['items']))