# -*- coding: utf-8 -*-
'''High-rate sampler for the intermittent 0xC0000005-at-interpreter-exit bug.

Historical symptom: pytest printed its full summary (so the suite itself passed),
then the process died with 0xC0000005. That window is interpreter finalize /
native teardown. The cheapest way to sample that window at high rate is to let a
short-lived child touch native code and then exit.

Each sample = one child interpreter. We record its NTSTATUS exit code, wall time,
and the tail of stderr (faulthandler writes 'Windows fatal exception: ...' there).

Usage (run from repo root, with the Python 3.13 interpreter):
  python exitloop.py --mode pass       --n 300 --out log_exitloop_pass.txt
  python exitloop.py --mode thread_uc  --n 200 --out log_exitloop_thread_uc.txt
'''
import argparse
import collections
import json
import os
import subprocess
import sys
import time

PY = sys.executable

# Every child body runs at module scope so that objects created in it are STILL
# ALIVE when the interpreter starts finalizing -- that is the whole point.
CHILDREN = {}

CHILDREN['pass'] = '''\
pass
'''

CHILDREN['imports'] = '''\
import unicorn
import tkinter
'''

# Uc alive at exit: finalize must free it through tp_dealloc.
CHILDREN['uc_create'] = '''\
import unicorn
u = unicorn.Uc(unicorn.UC_ARCH_ARM, unicorn.UC_MODE_ARM)
u.mem_map(0x1000, 0x1000)
u.mem_write(0x1000, bytes.fromhex('0100a0e31eff2fe1'))
'''

# Same, but freed explicitly before exit: exercises the dealloc path early.
CHILDREN['uc_free'] = '''\
import gc
import unicorn
u = unicorn.Uc(unicorn.UC_ARCH_ARM, unicorn.UC_MODE_ARM)
u.mem_map(0x1000, 0x1000)
u.mem_write(0x1000, bytes.fromhex('0100a0e31eff2fe1'))
del u
gc.collect()
'''

# Actually execute code, then exit with the Uc still alive.
CHILDREN['uc_run'] = '''\
import unicorn
u = unicorn.Uc(unicorn.UC_ARCH_ARM, unicorn.UC_MODE_ARM)
u.mem_map(0x1000, 0x1000)
u.mem_write(0x1000, bytes.fromhex('0100a0e31eff2fe1'))
u.emu_start(0x1000, 0x1004, timeout=1000000, count=0)
'''

# Several live Uc instances at exit (the full suite boots several CPUs).
CHILDREN['uc_many'] = '''\
import unicorn
us = []
for i in range(8):
    u = unicorn.Uc(unicorn.UC_ARCH_ARM, unicorn.UC_MODE_ARM)
    u.mem_map(0x1000, 0x1000)
    u.mem_write(0x1000, bytes.fromhex('0100a0e31eff2fe1'))
    u.emu_start(0x1000, 0x1004, timeout=1000000, count=0)
    us.append(u)
'''

# The k3ii/ui/session.py pattern: Unicorn owned by a daemon thread that is still
# inside uc_emu_start when the main thread returns. No join, no close.
CHILDREN['thread_uc'] = '''\
import threading
import time
import unicorn
u = unicorn.Uc(unicorn.UC_ARCH_ARM, unicorn.UC_MODE_ARM)
u.mem_map(0x1000, 0x10000)
u.mem_write(0x1000, bytes.fromhex('0100a0e3feffffea'))
def _loop():
    while True:
        try:
            u.emu_start(0x1000, 0x1008, timeout=20000, count=0)
        except Exception:
            return
t = threading.Thread(target=_loop, name='k3ii-session', daemon=True)
t.start()
time.sleep(0.05)
'''

# Control for thread_uc: the worker is joined and the Uc is closed properly.
CHILDREN['thread_uc_closed'] = '''\
import threading
import time
import unicorn
u = unicorn.Uc(unicorn.UC_ARCH_ARM, unicorn.UC_MODE_ARM)
u.mem_map(0x1000, 0x10000)
u.mem_write(0x1000, bytes.fromhex('0100a0e3feffffea'))
stop = threading.Event()
def _loop():
    while not stop.is_set():
        try:
            u.emu_start(0x1000, 0x1008, timeout=20000, count=0)
        except Exception:
            return
t = threading.Thread(target=_loop, name='k3ii-session', daemon=True)
t.start()
time.sleep(0.05)
stop.set()
t.join(5.0)
del u
'''

# Tk root teardown (note: the pytest suite never imports tkinter; kept as control).
CHILDREN['tk'] = '''\
import tkinter
r = tkinter.Tk()
r.withdraw()
r.update()
r.destroy()
'''



# Closest analogue to the real failure: real project objects (Cpu -> Uc -> LazyRam
# mmaps) are still ALIVE when the interpreter starts finalizing, which is exactly
# the state the pytest suite leaves behind at the end of a run.
CHILDREN['k3ii_exit'] = '''\
import pathlib
from k3ii.engine.cpu import Cpu
image = pathlib.Path('_analysis/p0_image.bin').read_bytes()
cs = [Cpu(image, mode='strict', with_devices=True) for _ in range(3)]
for _c in cs:
    _c.run(max_ins=3000)
'''

# Control for k3ii_exit: freed and collected before exit.
CHILDREN['k3ii_exit_gc'] = '''\
import gc
import pathlib
from k3ii.engine.cpu import Cpu
image = pathlib.Path('_analysis/p0_image.bin').read_bytes()
cs = [Cpu(image, mode='strict', with_devices=True) for _ in range(3)]
for _c in cs:
    _c.run(max_ins=3000)
del _c, cs
gc.collect()
'''


# The documented hazard, made explicit: a Uc that still maps a host pointer whose
# backing store was freed first. The keepalive in cpu.py:119 prevents this by
# refcount, but NOT when the Cpu is collected as cyclic garbage (gc clears instance
# dicts before it deallocates). Exit right after, so uc_close runs with a dangling
# region pointer during interpreter finalize.
CHILDREN['uaf_exit'] = '''\
import ctypes
import gc
import mmap
import unicorn
u = unicorn.Uc(unicorn.UC_ARCH_ARM, unicorn.UC_MODE_ARM)
size = 1 << 20
buf = mmap.mmap(-1, size)
arr = (ctypes.c_char * size).from_buffer(buf)
ptr = ctypes.addressof(arr)
u.mem_map_ptr(0x40000000, size, unicorn.UC_PROT_ALL, ptr)
arr = None
buf.close()
gc.collect()
'''

# Same, but one write through the dangling region first (the silent-corruption
# variant: if the address was reused by the heap, the write lands in live memory).
CHILDREN['uaf_write'] = '''\
import ctypes
import gc
import mmap
import unicorn
u = unicorn.Uc(unicorn.UC_ARCH_ARM, unicorn.UC_MODE_ARM)
size = 1 << 20
buf = mmap.mmap(-1, size)
arr = (ctypes.c_char * size).from_buffer(buf)
ptr = ctypes.addressof(arr)
u.mem_map_ptr(0x40000000, size, unicorn.UC_PROT_ALL, ptr)
keep = bytearray(4 << 20)
arr = None
buf.close()
gc.collect()
try:
    u.mem_write(0x40000000, b'X' * 64)
    print('WRITE_OK')
except Exception as exc:
    print('WRITE_RAISED', type(exc).__name__, exc)
'''


# Unicorn calling back INTO Python through a ctypes trampoline. The plain uc_*
# samples never crash, but a hook means libunicorn invokes a Python callable
# (libffi closure + GIL acquisition). If that fires while (or after) the
# interpreter is finalizing, the AV is not inside any ctypes call and cannot be
# converted to OSError -- which is exactly the shape of a fatal 0xC0000005.
CHILDREN['uc_hook_exit'] = '''\
import unicorn
from unicorn import UC_HOOK_CODE
u = unicorn.Uc(unicorn.UC_ARCH_ARM, unicorn.UC_MODE_ARM)
u.mem_map(0x1000, 0x1000)
u.mem_write(0x1000, bytes.fromhex('0100a0e31eff2fe1'))
hits = []
def cb(uc, address, size, user):
    hits.append(address)
    return True
u.hook_add(UC_HOOK_CODE, cb)
u.emu_start(0x1000, 0x1004, timeout=1000000, count=0)
print('HITS', len(hits))
'''

# The k3ii/ui/session.py shape with a real hooked Uc: a daemon thread keeps
# emulating (and firing Python hooks) while the main thread returns and the
# interpreter starts finalizing. No join, no close.
CHILDREN['thread_uc_hook'] = '''\
import threading
import time
import unicorn
from unicorn import UC_HOOK_CODE
u = unicorn.Uc(unicorn.UC_ARCH_ARM, unicorn.UC_MODE_ARM)
u.mem_map(0x1000, 0x10000)
u.mem_write(0x1000, bytes.fromhex('0100a0e3feffffea'))
counter = [0]
def cb(uc, address, size, user):
    counter[0] += 1
    return True
u.hook_add(UC_HOOK_CODE, cb)
def loop():
    while True:
        try:
            u.emu_start(0x1000, 0x1008, timeout=20000, count=0)
        except Exception:
            return
t = threading.Thread(target=loop, name='k3ii-session', daemon=True)
t.start()
time.sleep(0.05)
'''


# The project's own object graph, in the shape k3ii/ui/session.py actually uses in
# the application: a real hooked Cpu owned by the 'k3ii-session' daemon thread that
# is still inside uc_emu_start when close(timeout) gives up and main returns.
CHILDREN['k3ii_session_exit'] = '''\
import pathlib
import threading
import time
from k3ii.engine.cpu import Cpu
from k3ii.ui.session import EmulatorSession
image = pathlib.Path('_analysis/p0_image.bin').read_bytes()[:1 << 20]
cpu = Cpu(image, mode='strict', with_devices=True)
s = EmulatorSession(machine_factory=lambda: cpu)
s.boot('cold')
target = cpu.ins + 5000000
box = {'done': threading.Event(), 'result': None, 'error': None}
def hot():
    cpu._stop_reason = ''
    cpu.resume(target)
s._q.put((hot, (), {}, box))
time.sleep(0.05)
s.close(timeout=0.001)
'''


# Fair control for thread_uc_hook: NO python hooks at all, but the daemon thread is
# deep inside a single long uc_emu_start when main returns (timeout=0, huge count).
# If this also crashes, the necessary condition is 'engine still executing at
# uc_close time' and hooks are only one way to get there.
CHILDREN['thread_uc_long'] = '''\
import threading
import time
import unicorn
u = unicorn.Uc(unicorn.UC_ARCH_ARM, unicorn.UC_MODE_ARM)
u.mem_map(0x1000, 0x10000)
u.mem_write(0x1000, bytes.fromhex('0100a0e3feffffea'))
def loop():
    try:
        u.emu_start(0x1000, 0x1008, timeout=0, count=100000000)
    except Exception:
        pass
t = threading.Thread(target=loop, name='k3ii-session', daemon=True)
t.start()
time.sleep(0.02)
'''


def hexcode(rc):
    '''Map subprocess returncode to an unsigned NTSTATUS-style hex string.'''
    if rc is None:
        return 'None'
    if rc < 0:
        return '0x%08X' % (rc + (1 << 32))
    return '0x%08X' % rc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--mode', required=True, choices=sorted(CHILDREN))
    ap.add_argument('--n', type=int, default=100)
    ap.add_argument('--out', default=None)
    ap.add_argument('--timeout', type=float, default=120.0)
    ap.add_argument('--tail', type=int, default=12)
    args = ap.parse_args()

    code = CHILDREN[args.mode]
    out = args.out
    if out is None:
        out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                           'log_exitloop_%s.txt' % args.mode)
    log = open(out, 'w', encoding='utf-8')
    counts = collections.Counter()
    worst = []
    t_all = time.time()
    header = ('MODE %s  N %d  PY %s\nstart %s\n'
              % (args.mode, args.n, sys.version.replace(chr(10), ' '),
                 time.strftime('%Y-%m-%dT%H:%M:%S')))
    log.write(header)
    log.flush()
    for i in range(args.n):
        t0 = time.time()
        try:
            p = subprocess.run([PY, '-X', 'faulthandler', '-c', code],
                               capture_output=True, timeout=args.timeout)
            rc, err = p.returncode, p.stderr.decode('utf-8', 'replace')
        except subprocess.TimeoutExpired:
            rc, err = 'TIMEOUT', ''
        dt = time.time() - t0
        key = rc if rc == 'TIMEOUT' else hexcode(rc)
        counts[key] += 1
        line = '%5d  rc=%-12s %7.3fs' % (i, key, dt)
        if key not in ('0x00000000',):
            tail = [ln for ln in err.strip().splitlines() if ln.strip()][-args.tail:]
            worst.append((i, key, tail))
            line += '  ' + (' | '.join(tail) if tail else '(no stderr)')
        log.write(line + '\n')
        log.flush()
        if (i + 1) % 25 == 0:
            print('  %s: %d/%d  %s' % (args.mode, i + 1, args.n, dict(counts)), flush=True)
    total = time.time() - t_all
    summary = '\nSUMMARY mode=%s n=%d wall=%.1fs counts=%s\n' % (
        args.mode, args.n, total, dict(sorted(counts.items())))
    log.write(summary)
    bad = sum(v for k, v in counts.items() if k != '0x00000000')
    log.write('NONZERO_EXITS %d / %d (%.2f%%)\n' % (bad, args.n, 100.0 * bad / args.n))
    if worst:
        log.write('FIRST_BAD %r\n' % (worst[0],))
    log.close()
    print(summary, flush=True)
    print('NONZERO_EXITS %d / %d' % (bad, args.n), flush=True)
    return 0 if bad == 0 else 2


if __name__ == '__main__':
    sys.exit(main())