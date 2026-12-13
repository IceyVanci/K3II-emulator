# -*- coding: utf-8 -*-
'''Does cpu.py's keepalive survive cycle collection?

cpu.py:119 does `mu._lazy_keepalive = self.rams` so the Uc keeps the LazyRam
backing stores alive. That guarantees ordering when the last reference is dropped
(refcount path: the object is deallocated, THEN its dict is cleared).

Under cyclic GC the order is reversed: gc calls tp_clear on every unreachable
object BEFORE it deallocates any of them, so the Uc loses `_lazy_keepalive` while
the Uc itself is still alive. This probe measures that ordering directly instead
of asserting it.'''
import gc
import pathlib
import sys
import weakref

ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))

import unicorn
from k3ii.bus.memory import LazyRam

log = []

u = unicorn.Uc(unicorn.UC_ARCH_ARM, unicorn.UC_MODE_ARM)
ram = LazyRam('probe', 0x40000000, 1 << 20)
ram.map_into(u)
u._lazy_keepalive = [ram]          # exactly what k3ii/engine/cpu.py:119 does
u._raw_ptr = ram._ptr

weakref.finalize(ram, lambda: log.append('1) LazyRam backing store freed'))
weakref.finalize(u, lambda: log.append('2) Uc object finalized (uc_close runs here)'))


class Holder:
    pass


h = Holder()
h.u = u
u._h = h                            # reference cycle, like Cpu <-> Router
del u, ram, h
gc.collect()
print('dealloc order under CYCLIC gc:')
for line in log:
    print('   ', line)

# control: same objects, no cycle -> refcount path
log.clear()
u2 = unicorn.Uc(unicorn.UC_ARCH_ARM, unicorn.UC_MODE_ARM)
ram2 = LazyRam('probe2', 0x40000000, 1 << 20)
ram2.map_into(u2)
u2._lazy_keepalive = [ram2]
weakref.finalize(ram2, lambda: log.append('1) LazyRam backing store freed'))
weakref.finalize(u2, lambda: log.append('2) Uc object finalized (uc_close runs here)'))
del u2
gc.collect()
print('dealloc order on REFCOUNT path (keepalive works):')
for line in log:
    print('   ', line)