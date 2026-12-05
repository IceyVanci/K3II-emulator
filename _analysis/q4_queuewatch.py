# -*- coding: utf-8 -*-
# Q4：B 族工人从 ctx+0x10 的队列里取工作项。整场启动里，这个队列被谁写过（= 谁投过工作项）？
import sys, os, gc, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_MEM_WRITE, UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_PC
from k3ii.engine import snapshot as S
from k3ii.engine.cpu import Cpu
TB, ST = 0x409F8008, 0xF0
img = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
cpu0, _ = S.restore(img, S.read(os.path.join(root, '_checkpoints', 'boot.k3s')), mode='strict', with_devices=True)
mu0 = cpu0.mu
def u32(mu, a):
    try: return int.from_bytes(bytes(mu.mem_read(a, 4)), 'little')
    except Exception: return None
probe = {}
for slot in range(96):
    t = TB + slot * ST
    try: st = bytes(mu0.mem_read(t + 0x3B, 1))[0]
    except Exception: break
    if st != 2: continue
    ctx = u32(mu0, t + 0x0C)
    if not (ctx and 0x40000000 <= ctx < 0x40C00000): continue
    vt = u32(mu0, ctx)
    if vt is None: continue
    run = u32(mu0, vt + 8)
    if run == 0x026FEA50 or run == 0x026FEA48:
        q = u32(mu0, ctx + 0x10)
        probe[slot] = dict(ctx=ctx, queue=q, wait=u32(mu0, t + 0x4C))
print('找到 B 族工人槽 %d 个（run=0x026FEA50）' % len(probe))
for slot in sorted(probe)[:6]:
    p = probe[slot]
    print('   槽 %2d ctx=0x%08X queue(ctx+0x10)=0x%08X 等待对象=0x%08X'
          % (slot, p['ctx'], p['queue'] or 0, p['wait'] or 0))
del cpu0; gc.collect()
cpu = Cpu(img, mode='strict', with_devices=True); cpu.timer_enable = True
targets = sorted({(p['queue'] or 0) for p in probe.values() if p['queue']})
print('')
print('要监视的队列对象 %d 个：%s' % (len(targets), ['0x%08X' % q for q in targets[:8]]))
recs = []
cnt = collections.Counter()
def on_w(u, access, address, size, value, user):
    for q in targets:
        if q <= address < q + 0x40:
            cnt[(q, address - q)] += 1
            if len(recs) < 20:
                recs.append((cpu.ins, cpu.timer_ticks, u.reg_read(UC_ARM_REG_PC), q, address - q, value & 0xFFFFFFFF))
            break
for q in targets:
    cpu.mu.hook_add(UC_HOOK_MEM_WRITE, on_w, begin=q, end=q + 0x3F)
cpu._stop_reason = ''
cpu.run(entry=0x02000200, max_ins=1_150_000_000)
print('整场启动里，这些队列对象被写 %d 次' % sum(cnt.values()))
if not recs:
    print('   >>> 一次都没有：没有任何人往工人队列里投过工作项')
for ins, t, pc, q, off, v in recs[:20]:
    print('   ins=%-11d t=%-5d pc=0x%08X 队列0x%08X [+0x%02X]=0x%08X' % (ins, t, pc, q, off, v))
