# -*- coding: utf-8 -*-
# M11-A2：用**真实机器**验证 EmulatorSession（快照恢复 + 工作线程 + run/state）
import sys, time
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, '.')
from k3ii.ui.session import EmulatorSession
t0 = time.time()
s = EmulatorSession().start()
try:
    st = s.boot('checkpoint')
    t1 = time.time()
    print('boot 用时 %.1f s' % (t1 - t0))
    print('  ins=%s ticks=%s stop=%r devices=%s frames=%s console=%r' % (
          st['ins'], st['ticks'], st['stop'], st['devices'], st['frames'], st['console'][:12]))
    st2 = s.state()
    print('  state 与 boot 一致: %s' % (st2['ins'] == st['ins']))
    t2 = time.time()
    st3 = s.run(100_000)
    print('run(100k) 用时 %.1f s  ins=%s stop=%r' % (time.time() - t2, st3['ins'], st3['stop']))
    print('  线程名: %r' % s.call(lambda: __import__('threading').current_thread().name))
finally:
    s.close()
print('总用时 %.1f s' % (time.time() - t0))
