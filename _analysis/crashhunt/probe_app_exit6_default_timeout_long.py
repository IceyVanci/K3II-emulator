# -*- coding: utf-8 -*-
'''The realistic application case with the DEFAULT 5 s join cap: the worker is in
a long advance (max_ins=100_000_000; this build runs the firmware at roughly
0.5 M ins/s, so the advance lasts minutes), the user closes the window, app.close()
-> session.close() waits its default 5 s, gives up, and main returns.'''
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


t0 = time.time()
s._q.put((hot, (), {}, box))
time.sleep(0.2)
s.close()                      # DEFAULT timeout=5.0, exactly what app.close() uses
print('close() returned after %.2fs, worker alive=%s, hot done=%s'
      % (time.time() - t0, s._thread.is_alive(), box['done'].is_set()), flush=True)
print('MAIN RETURNS WHILE WORKER IS INSIDE uc_emu_start', flush=True)