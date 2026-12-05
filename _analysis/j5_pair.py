# -*- coding: utf-8 -*-
# 甲-4：把 98 次投递的 (句柄, 掩码) 与检查点里等待者的 (句柄, 掩码, 模式) 做全量配对。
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
waiters = {}
for slot in range(96):
    t = TB + slot * ST
    try:
        st = bytes(mu0.mem_read(t + 0x3B, 1))[0]
    except Exception: break
    if st != 2: continue
    obj = u32(mu0, t + 0x4C)
    if not (obj and 0x40000000 <= obj < 0x40C00000): continue
    mask = u32(mu0, t + 0x54) or 0
    mode = u32(mu0, t + 0x58) or 0
    if BASE_A <= obj < BASE_A + 256 * 0x20:
        h = (obj - BASE_A) // 0x20 + 1
    else:
        h = -1
    waiters[slot] = dict(obj=obj, handle=h, mask=mask, mode=mode)
print('检查点里等待中的任务 %d 个，句柄可解析 %d 个'
      % (len(waiters), sum(1 for w in waiters.values() if w['handle'] > 0)))
del cpu0; gc.collect()
cpu = Cpu(img, mode='strict', with_devices=True); cpu.timer_enable = True
deliveries = []
def on_c(u, address, size, user):
    deliveries.append((cpu.ins, cpu.timer_ticks,
                       u.reg_read(UC_ARM_REG_R0) & 0xFFFFFFFF,
                       u.reg_read(UC_ARM_REG_R1) & 0xFFFFFFFF,
                       u.reg_read(UC_ARM_REG_R5) & 0xFFFFFFFF))
cpu.mu.hook_add(UC_HOOK_CODE, on_c, begin=0x0212A810, end=0x0212A810)
cpu._stop_reason = ''
cpu.run(entry=0x02000200, max_ins=1_150_000_000)
print('整场投递 %d 次' % len(deliveries))
bases = collections.Counter(b for _, _, b, _, _ in deliveries)
print('投递时的表基址 r0：%s' % {hex(k): v for k, v in bases.items()})
byh = collections.defaultdict(list)
for slot, w in waiters.items():
    if w['handle'] > 0: byh[w['handle']].append((slot, w))
def matches(mode, wmask, dmask):
    if mode & 1:
        return (wmask & dmask) != 0
    return (wmask & (~dmask) & 0xFFFFFFFF) == 0
hit = []
for ins, t, base, h, dm in deliveries:
    for slot, w in byh.get(h, []):
        if matches(w['mode'], w['mask'], dm):
            hit.append((ins, t, h, dm, slot, w['mask'], w['mode']))
print('')
print('按唤醒核心的匹配规则，应当匹配的对数 = %d' % len(hit))
for x in hit[:12]:
    print('   ins=%-11d t=%-5d 句柄=0x%02X 投递=0x%08X -> 槽 %d（等待 0x%08X 模式 %d）' % x)
if not hit:
    print('   （一对都不匹配）')
print('')
print('投递句柄集合：%s' % sorted({h for _, _, _, h, _ in deliveries}))
print('等待句柄集合（前 40）：%s' % sorted([w['handle'] for w in waiters.values() if w['handle'] > 0])[:40])
