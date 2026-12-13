# -*- coding: utf-8 -*-
'''App-faithful exit test v2: the 'k3ii-session' worker is provably inside
uc_emu_start on the real hooked Cpu when main returns and close(timeout) gives up.'''
import pathlib
import sys
import threading
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))

from k3ii.ui.session import EmulatorSession, load_cold_machine

cpu = load_cold_machine()
print('cold boot done, ins =', cpu.ins, flush=True)
s = EmulatorSession(machine_factory=lambda: cpu)
s.start()
box = {'done': threading.Event(), 'result': None, 'error': None}


def hot():
    cpu._stop_reason = ''
    return cpu.run(entry=cpu.reset_entry, max_ins=100_000_000)


s._q.put((hot, (), {}, box))
time.sleep(0.3)
print('worker alive', s._thread.is_alive(), 'hot done', box['done'].is_set(),
      'err', repr(box['error']), flush=True)
s.close(timeout=0.001)
print('after close alive', s._thread.is_alive(), flush=True)
print('EXITING WHILE WORKER IS INSIDE uc_emu_start', flush=True)