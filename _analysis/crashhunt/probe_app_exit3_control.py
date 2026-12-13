# -*- coding: utf-8 -*-
'''CONTROL for probe_app_exit2.py: identical worker, but the session is shut down
properly (close() joins the worker before the interpreter finalizes). If this exits 0
every time, the crash is caused by the un-joined worker, not by the object graph.'''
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
    return cpu.run(entry=cpu.reset_entry, max_ins=3_000_000)


s._q.put((hot, (), {}, box))
time.sleep(0.3)
s.close(timeout=120.0)
print('joined:', not s._thread.is_alive(), 'hot done:', box['done'].is_set(),
      'err:', repr(box['error']), flush=True)
print('CLEAN EXIT AFTER PROPER JOIN', flush=True)