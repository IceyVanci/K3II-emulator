# -*- coding: utf-8 -*-
'''Diagnostic: is the k3ii Session worker really emulating when main returns?'''
import pathlib
import sys
import threading
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))

from k3ii.engine.cpu import Cpu
from k3ii.ui.session import EmulatorSession

image = pathlib.Path('_analysis/p0_image.bin').read_bytes()[:1 << 20]
cpu = Cpu(image, mode='strict', with_devices=True)
print('cpu.ins', cpu.ins, 'entry', hex(cpu.reset_entry), flush=True)
s = EmulatorSession(machine_factory=lambda: cpu)
s.boot('cold')
box = {'done': threading.Event(), 'result': None, 'error': None}


def hot():
    cpu._stop_reason = ''
    return cpu.run(entry=cpu.reset_entry, max_ins=5_000_000)


s._q.put((hot, (), {}, box))
time.sleep(0.05)
print('worker alive', s._thread.is_alive(), 'box.done', box['done'].is_set(),
      'err', repr(box['error']), 'ins', cpu.ins, flush=True)
s.close(timeout=0.001)
print('after close alive', s._thread.is_alive(), 'ins', cpu.ins, flush=True)
time.sleep(0.2)
print('later ins', cpu.ins, 'alive', s._thread.is_alive(), flush=True)
print('EXITING WITH LIVE WORKER', flush=True)