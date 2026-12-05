# -*- coding: utf-8 -*-
# P0'-b：**每个等待者到底在等什么**：把整场启动 98 次投递的掩码累加起来，
#   与每个等待者的等待掩码相减，得到“已收到哪些位 / 还缺哪些位”。
import sys, os, gc, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R5
from k3ii.engine import snapshot as S
from k3ii.engine.cpu import Cpu
TB, ST = 0x409F8008, 0xF0
BASE_A = 0x40A01808
img = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
cpu0, _ = S.restore(img, S.read(os.path.join(root, '_checkpoints', 'boot.k3s')), mode='strict', with_devices=True)
mu0 = cpu0.mu
def u32(mu, a):
    try: return int.from_bytes(bytes(mu.mem_read(a, 4)), 'little')
    except Exception: return None
waiters = []
for slot in range(96):
    t = TB + slot * ST
    try: st = bytes(mu0.mem_read(t + 0x3B, 1))[0]
    except Exception: break
    if st != 2: continue
    obj = u32(mu0, t + 0x4C)
    if not (obj and 0x40000000 <= obj < 0x40C00000): continue
    mask = u32(mu0, t + 0x54) or 0
    mode = u32(mu0, t + 0x58) or 0
    h = (obj - BASE_A) // 0x20 + 1 if BASE_A <= obj < BASE_A + 256 * 0x20 else -1
    o8 = u32(mu0, obj + 0x08)
    waiters.append(dict(slot=slot, obj=obj, handle=h, stored=o8, mask=mask, mode=mode))
del cpu0; gc.collect()
cpu = Cpu(img, mode='strict', with_devices=True); cpu.timer_enable = True
deliv = collections.Counter()
def on_c(u, address, size, user):
    deliv[u.reg_read(UC_ARM_REG_R1) & 0xFFFFFFFF] |= (u.reg_read(UC_ARM_REG_R5) & 0xFFFFFFFF)
cpu.mu.hook_add(UC_HOOK_CODE, on_c, begin=0x0212A810, end=0x0212A810)
cpu._stop_reason = ''
cpu.run(entry=0x02000200, max_ins=1_150_000_000)
print('等待者 %d 个；整场投递涉及 %d 个句柄' % (len(waiters), len(deliv)))
print('')
print('槽  句柄  等待掩码    模式  已收到位    还缺的位    是否曾被唤醒过')
n_woke = n_stuck = 0
rows = []
for w in sorted(waiters, key=lambda x: x['slot']):
    h = w['handle']
    got = deliv.get(h, 0) & w['mask'] if h > 0 else 0
    miss = w['mask'] & ~got & 0xFFFFFFFF
    woke = (got != 0)
    if woke: n_woke += 1
    else: n_stuck += 1
    rows.append((w['slot'], h, w['mask'], w['mode'], got, miss, woke))
for slot, h, mask, mode, got, miss, woke in rows:
    print('%2d   %4d  0x%08X  %d     0x%08X  0x%08X   %s'
          % (slot, h, mask, mode, got, miss, '是' if woke else '否'))
print('')
print('收到过匹配位的等待者：%d 个；**一个匹配位都没收到的：%d 个**' % (n_woke, n_stuck))
print('')
miss_all = collections.Counter()
for slot, h, mask, mode, got, miss, woke in rows:
    for b in range(32):
        if miss >> b & 1: miss_all[b] += 1
print('缺失位按位统计（有多少个等待者缺这一位）：')
for b, n in sorted(miss_all.items()):
    print('   bit %2d (0x%08X)  %d 个任务在等' % (b, 1 << b, n))
