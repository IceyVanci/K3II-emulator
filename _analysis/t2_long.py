# -*- coding: utf-8 -*-
# T2：跑 5e9 条（≈50000 ticks），看会不会出现新东西。逐地址挂钩，避免全范围回调太慢。
import sys, os, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE
from k3ii.engine.cpu import Cpu
img = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
TB, ST, NSLOT = 0x409F8008, 0xF0, 96
DPU_LO, DPU_HI = 0x20800000, 0x20830000
WATCH = {0x0212A810: 'wake_core', 0x0212A6E0: 'event_set', 0x0212A9C8: 'event_wait',
         0x0213F4FC: 'ready_insert', 0x0213F008: 'make_ready', 0x0212C71C: 'pool_create'}
cpu = Cpu(img, mode='strict', with_devices=True); cpu.timer_enable = True
hits = collections.Counter(); dpu = {'n': 0}; devw = {'n': 0}
devs = [(d.base, d.base + d.size) for d in cpu.router.devices]
def mk(name):
    def f(u, address, size, user):
        hits[name] += 1
    return f
for a, n in WATCH.items():
    cpu.mu.hook_add(UC_HOOK_CODE, mk(n), begin=a, end=a)
def on_w(u, access, address, size, value, user):
    if DPU_LO <= address < DPU_HI: dpu['n'] += 1
    for lo, hi in devs:
        if lo <= address < hi: devw['n'] += 1; break
cpu.mu.hook_add(UC_HOOK_MEM_WRITE, on_w)
cpu._stop_reason = ''
cpu.run(entry=0x02000200, max_ins=5_000_000_000)
print('跑到 ins=%d ticks=%d stop=%s' % (cpu.ins, cpu.timer_ticks, cpu._stop_reason))
print('计数器: %s' % dict(hits))
print('DPU 写=%d 设备写=%d' % (dpu['n'], devw['n']))
def u8(a):
    try: return bytes(cpu.mu.mem_read(a, 1))[0]
    except Exception: return -1
dist = collections.Counter()
for s in range(NSLOT):
    v = u8(TB + s * ST + 0x3B)
    if v < 0: break
    dist[v] += 1
print('TCB 分布: %s' % dict(sorted(dist.items())))
uart = ''
for d in cpu.router.devices:
    if hasattr(d, 'get_text'): uart = d.get_text(); break
print('控制台: %r' % uart[:60])
