# -*- coding: utf-8 -*-
'''In-process churn: create/destroy the emulator objects the pytest suite creates
and destroys, thousands of times per minute inside one interpreter.

Rationale: the historical failure is 0xC0000005 AFTER pytest printed its summary,
i.e. during native teardown, and the documented hazard in k3ii/engine/cpu.py is
that the LazyRam backing stores (anonymous mmap + ctypes array + raw host pointer
handed to Uc.mem_map_ptr) must outlive the Unicorn Uc that points at them. The
obvious remaining hole is cyclic collection: gc clears instance dicts BEFORE it
deallocates, so a Uc can lose its '_lazy_keepalive' reference before uc_close runs.

Every iteration writes a heartbeat line to the log, so if the process dies without
a Python traceback the last line names the exact stage that killed it.

Usage (from repo root, Python 3.13):
  python churn.py --mode cpu_cycle --n 120
  python churn.py --mode uc        --n 20000
  python churn.py --mode ram_badorder --n 1
'''
import argparse
import gc
import os
import pathlib
import sys
import time
import traceback

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
IMAGE = ROOT / '_analysis' / 'p0_image.bin'

LOG = None


def log_open(mode):
    p = HERE / ('log_churn_%s.txt' % mode)
    f = open(p, 'w', encoding='utf-8')
    f.write('# churn mode=%s py=%s\n' % (mode, sys.version.replace(chr(10), ' ')))
    f.flush()
    return f


def beat(msg):
    LOG.write('%s %s\n' % (time.strftime('%H:%M:%S'), msg))
    LOG.flush()


def load_image(limit_mb=None):
    data = IMAGE.read_bytes()
    if limit_mb:
        data = data[: limit_mb * 1024 * 1024]
    return data


def mode_uc(n, image, run_ins):
    '''Raw Unicorn churn: the innermost object of every Cpu.'''
    import unicorn
    from unicorn.arm_const import UC_CPU_ARM_CORTEX_A9
    for i in range(n):
        beat('i=%d alloc' % i)
        u = unicorn.Uc(unicorn.UC_ARCH_ARM, unicorn.UC_MODE_ARM)
        u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A9)
        u.mem_map(0x1000, 0x1000)
        u.mem_write(0x1000, bytes.fromhex('0100a0e31eff2fe1'))
        beat('i=%d run' % i)
        u.emu_start(0x1000, 0x1004, timeout=1000000, count=0)
        beat('i=%d free' % i)
        del u
        gc.collect()
    return n


def mode_cpu(n, image, run_ins, verbose_every=10):
    '''Construct and drop a real k3ii Cpu (refcount frees, no forced cycle GC).'''
    from k3ii.engine.cpu import Cpu
    for i in range(n):
        beat('i=%d construct' % i)
        c = Cpu(image, mode='strict', with_devices=True)
        if run_ins:
            beat('i=%d run' % i)
            c.run(max_ins=run_ins)
        beat('i=%d drop' % i)
        del c
        if (i + 1) % verbose_every == 0:
            beat('i=%d gc' % i)
            gc.collect()
    return n


def mode_cpu_cycle(n, image, run_ins):
    '''Same, but force a full cyclic collection every iteration.

    gc.collect() clears instance dicts before it deallocates, which is exactly how
    a Uc can lose its keepalive reference while the raw mmap pointer is still
    registered -- the hypothesized remaining hole.'''
    from k3ii.engine.cpu import Cpu
    for i in range(n):
        beat('i=%d construct' % i)
        c = Cpu(image, mode='strict', with_devices=True)
        if run_ins:
            beat('i=%d run' % i)
            c.run(max_ins=run_ins)
        beat('i=%d drop' % i)
        del c
        beat('i=%d gc_collect' % i)
        gc.collect()
    return n


def mode_cpu_peek(n, image, run_ins):
    '''Drop the Cpu, then keep poking the orphaned Uc: if the mmap backing store was
    freed first, the next Unicorn call on the orphan is the one that faults.'''
    from k3ii.engine.cpu import Cpu
    for i in range(n):
        beat('i=%d construct' % i)
        c = Cpu(image, mode='strict', with_devices=True)
        mu = c.mu
        beat('i=%d drop_cpu' % i)
        del c
        gc.collect()
        beat('i=%d poke' % i)
        mu.mem_map(0x7000000, 0x1000)
        mu.mem_write(0x7000000, b'\x01\x00\xa0\xe3')
        beat('i=%d free_uc' % i)
        del mu
        gc.collect()
    return n


def mode_ram_badorder(n, image, run_ins):
    '''Deliberate proof that the LazyRam/Uc pointer contract can fault.

    Frees the backing store first, then touches the address through the still-live
    Uc. Expected (if the hypothesis is right): 0xC0000005. This proves the
    mechanism, not that the suite takes this path.'''
    import ctypes
    import mmap
    import unicorn
    uc = unicorn.Uc(unicorn.UC_ARCH_ARM, unicorn.UC_MODE_ARM)
    size = 1 << 20
    buf = mmap.mmap(-1, size)
    arr = (ctypes.c_char * size).from_buffer(buf)
    ptr = ctypes.addressof(arr)
    uc.mem_map_ptr(0x40000000, size, unicorn.UC_PROT_ALL, ptr)
    beat('mapped_ptr=0x%X' % ptr)
    del arr
    del buf
    gc.collect()
    beat('backing_freed_now_touch')
    uc.mem_write(0x40000000, b'ABCDEFGH')
    beat('survived_touch value=%r' % uc.mem_read(0x40000000, 8))
    return 1


def mode_tk(n, image, run_ins):
    import tkinter
    for i in range(n):
        beat('i=%d Tk' % i)
        r = tkinter.Tk()
        r.withdraw()
        r.update()
        beat('i=%d destroy' % i)
        r.destroy()
        del r
        gc.collect()
    return n


def mode_sess(n, image, run_ins):
    '''The k3ii/ui/session.py daemon-thread lifecycle, with a fake machine.'''
    from k3ii.ui.session import EmulatorSession

    class FakeRouter:
        devices = []

    class FakeMachine:
        def __init__(self):
            self.ins = 0
            self.timer_ticks = 0
            self._stop_reason = ''
            self.router = FakeRouter()

        def resume(self, target):
            self.ins = int(target)
            return {'instructions': self.ins, 'stop_reason': '', 'advanced': 0}

    for i in range(n):
        beat('i=%d start' % i)
        m = FakeMachine()
        s = EmulatorSession(machine_factory=lambda: m)
        s.boot('cold')
        s.run(10)
        beat('i=%d close' % i)
        s.close()
        del s, m
        gc.collect()
    return n


def mode_fresh_zero(n, image, run_ins):
    '''Detect SILENT corruption of the anonymous-mmap RAM backing.

    A fresh LazyRam is zero-filled by the OS. So if a newly constructed Cpu ever
    sees non-zero bytes at low DRAM offsets that its own (zeroed) image cannot have
    produced, some earlier engine wrote into address space that was later reused --
    the 'heap corruption at exit' variant that never raises anything.'''
    from k3ii.engine.cpu import Cpu
    bad = 0
    for i in range(n):
        beat('i=%d construct' % i)
        c = Cpu(image, mode='strict', with_devices=True)
        ram = c.ram
        offsets = (0, 0x1000, 0x100000, ram.size // 2)
        vals = []
        for off in offsets:
            try:
                vals.append(ram.read_u32(ram.base + off))
            except Exception:
                vals.append(None)
        beat('i=%d fresh_ram=%r' % (i, vals))
        if any(v for v in vals if v):
            bad += 1
            beat('NONZERO_FRESH_RAM i=%d vals=%r' % (i, vals))
        if run_ins:
            try:
                c.run(max_ins=run_ins)
            except Exception as exc:
                beat('i=%d run_raised %r' % (i, exc))
        del c
        gc.collect()
    beat('fresh_zero_done bad=%d of %d' % (bad, n))
    return n


MODES = {'uc': mode_uc, 'cpu': mode_cpu, 'cpu_cycle': mode_cpu_cycle,
         'cpu_peek': mode_cpu_peek, 'ram_badorder': mode_ram_badorder,
         'tk': mode_tk, 'sess': mode_sess, 'fresh_zero': mode_fresh_zero}


def main():
    global LOG
    ap = argparse.ArgumentParser()
    ap.add_argument('--mode', required=True, choices=sorted(MODES))
    ap.add_argument('--n', type=int, default=100)
    ap.add_argument('--ins', type=int, default=0,
                    help='instructions to execute per iteration (0 = none)')
    ap.add_argument('--image-mb', type=int, default=None,
                    help='truncate the firmware image (speed knob)')
    args = ap.parse_args()

    sys.path.insert(0, str(ROOT))
    LOG = log_open(args.mode)
    import faulthandler
    fh = open(str(HERE / ('log_churn_%s.faulthandler.txt' % args.mode)), 'w')
    faulthandler.enable(file=fh, all_threads=True)

    image = None
    if args.mode.startswith('cpu') or args.mode == 'fresh_zero':
        image = load_image(args.image_mb)
    beat('BEGIN mode=%s n=%d ins=%d image=%s' %
         (args.mode, args.n, args.ins,
          ('%d bytes' % len(image)) if image is not None else 'n/a'))
    t0 = time.time()
    try:
        done = MODES[args.mode](args.n, image, args.ins)
    except BaseException:
        LOG.write(traceback.format_exc())
        LOG.flush()
        raise
    dt = time.time() - t0
    beat('END iterations=%d wall=%.1fs rate=%.1f/s' % (done, dt, done / dt))
    print('OK mode=%s iterations=%d wall=%.1fs rate=%.1f/s log=%s'
          % (args.mode, done, dt, done / dt, LOG.name), flush=True)
    LOG.close()
    return 0


if __name__ == '__main__':
    sys.exit(main())