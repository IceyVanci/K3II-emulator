# -*- coding: utf-8 -*-
'''Mitigation proof: identical to probe_app_exit2.py, but the process leaves through
os._exit(0) instead of returning from main, so Py_FinalizeEx (and its atexit
weakref._exitfunc -> uc_close) never runs. Expect: exit 0, no access violation.'''
import os
import pathlib
import sys
import threading
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))

from k3ii.ui.session import EmulatorSession, load_cold_machine

cpu = load_cold_machine()
s = EmulatorSession(machine_factory=lambda: cpu)
s.start()
box = {'done': threading.Event(), 'result': None, 'error': None}


def hot():
    cpu._stop_reason = ''
    return cpu.run(entry=cpu.reset_entry, max_ins=100_000_000)


s._q.put((hot, (), {}, box))
time.sleep(0.3)
s.close(timeout=0.001)
print('worker still alive:', s._thread.is_alive(), flush=True)
print('leaving via os._exit(0) -- skips Py_FinalizeEx / atexit uc_close', flush=True)
sys.stdout.flush()
os._exit(0)