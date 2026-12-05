# -*- coding: utf-8 -*-
# Q5：修正监视目标 —— 队列结构在 DRAM 的 ctx+0x10（不是它指向的静态描述符）。
import sys, os, gc, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_MEM_WRITE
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
qaddrs = []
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
    if run == 0x026FEA50:
        qaddrs.append(ctx + 0x10)
qaddrs = sorted(set(qaddrs))
print('B 族工人队列结构（DRAM）共 %d 个，前 6：%s' % (len(qaddrs), ['0x%08X' % q for q in qaddrs[:6]]))
print('每个结构的内容（前 4 个字）：')
for q in qaddrs[:4]:
    print('   0x%08X: %s' % (q, ['0x%08X' % (u32(mu0, q + k) or 0) for k in (0, 4, 8, 0xC)]))
del cpu0; gc.collect()
cpu = Cpu(img, mode='strict', with_devices=True); cpu.timer_enable = True
recs = []; cnt = collections.Counter()
def on_w(u, access, address, size, value, user):
    for q in qaddrs:
        if q <= address < q + 0x20:
            cnt[address - q] += 1
            if len(recs) < 20:
                recs.append((cpu.ins, cpu.timer_ticks, u.reg_read(UC_ARM_REG_PC), q, address - q, value & 0xFFFFFFFF))
            break
for q in qaddrs:
    cpu.mu.hook_add(UC_HOOK_MEM_WRITE, on_w, begin=q, end=q + 0x1F)
cpu._stop_reason = ''
cpu.run(entry=0x02000200, max_ins=1_150_000_000)
print('')
print('整场启动里，这 %d 个队列结构被写 %d 次，按偏移: %s'
      % (len(qaddrs), sum(cnt.values()), dict(sorted(cnt.items()))))
for ins, t, pc, q, off, v in recs[:20]:
    print('   ins=%-11d t=%-5d pc=0x%08X 队列0x%08X [+0x%02X]=0x%08X' % (ins, t, pc, q, off, v))
