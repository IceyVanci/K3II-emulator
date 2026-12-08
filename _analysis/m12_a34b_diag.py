# -*- coding: utf-8 -*-
# M12-A34b：诊断 —— 会话里的机器做 bring_up 为什么 pump 不到
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, '.')
from k3ii.ui.session import EmulatorSession
from k3ii.host.display_bringup import DisplayBringup
s = EmulatorSession().start()
try:
    s.boot('checkpoint')
    m = s.machine()
    print('machine ins=%s timer_enable=%s irq_period=%s'
          % (m.ins, getattr(m,'timer_enable',None), getattr(m,'irq_period',None)))
    b = DisplayBringup(m)
    res = b.bring_up()
    print('直接调用 bring_up: ok=%s reason=%s' % (res.get('ok'), res.get('reason')))
    if res.get('ok'):
        print('  steps=%s' % {k: ('%08X'%v if v is not None else None) for k,v in res['steps'].items()})
        print('  commits=%s frames=%s' % (res.get('commits'), res.get('frames')))
finally:
    s.close()
