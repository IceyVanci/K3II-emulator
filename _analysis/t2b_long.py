# -*- coding: utf-8 -*-
# T2b：跑 3e9 条（≈30000 ticks），只看事件相关计数器（不挂写钩子，避免过慢）。
import sys, os, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_CODE
from k3ii.engine.cpu import Cpu
img = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
TB, ST, NSLOT = 0x409F8008, 0xF0, 96
WATCH = {0x0212A810: 'wake_core', 0x0212A6E0: 'event_set', 0x0212A9C8: 'event_wait',
         0x0213F4FC: 'ready_insert', 0x0213F008: 'make_ready', 0x024F4050: 'dpu_present',
         0x024B73C0: 'dpu_upload_api'}
cpu = Cpu(img, mode='strict', with_devices=True); cpu.timer_enable = True
hits = collections.Counter(); first = {}
def mk(name):
    def f(u, address, size, user):
        hits[name] += 1
        if name not in first: first[name] = (cpu.ins, cpu.timer_ticks)
    return f
for a, n in WATCH.items():
    cpu.mu.hook_add(UC_HOOK_CODE, mk(n), begin=a, end=a)
cpu._stop_reason = ''
cpu.run(entry=0x02000200, max_ins=3_000_000_000)
print('跑到 ins=%d ticks=%d stop=%s' % (cpu.ins, cpu.timer_ticks, cpu._stop_reason))
print('%-16s %8s  %s' % ('计数器', '次数', '首次(ins/t)'))
for n in WATCH.values():
    f = first.get(n)
    print('%-16s %8d  %s' % (n, hits.get(n, 0), ('%d / %d' % f) if f else ''))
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
