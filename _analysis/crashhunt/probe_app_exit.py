# -*- coding: utf-8 -*-
'''App-faithful exit test: the Session worker runs the REAL cold-boot loader
(exactly what k3ii/ui/session.py does for the application), main gives up on
close(timeout) and the interpreter starts finalizing while the worker is still
inside uc_emu_start on a hooked Cpu.'''
import pathlib
import sys
import threading
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))

from k3ii.ui.session import EmulatorSession, load_cold_machine

s = EmulatorSession()
s.start()
box = {'done': threading.Event(), 'result': None, 'error': None}
s._q.put((load_cold_machine, (), {}, box))
time.sleep(0.05)
print('worker alive', s._thread.is_alive(), 'boot done', box['done'].is_set(),
      'err', repr(box['error']), flush=True)
s.close(timeout=0.001)
print('after close alive', s._thread.is_alive(), 'boot done', box['done'].is_set(), flush=True)
print('EXITING WITH WORKER STILL IN COLD BOOT', flush=True)