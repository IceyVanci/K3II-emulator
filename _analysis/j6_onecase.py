# -*- coding: utf-8 -*-
# 甲-5：抓一次真实投递（句柄 0x80 -> 槽 77），看唤醒核心到底把任务怎么了。
import sys, os, gc, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R5, UC_ARM_REG_PC
from k3ii.engine import snapshot as S
from k3ii.engine.cpu import Cpu
TB, ST = 0x409F8008, 0xF0
BASE_A = 0x40A01808
READY = 0x40308E20
img = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
cpu0, _ = S.restore(img, S.read(os.path.join(root, '_checkpoints', 'boot.k3s')), mode='strict', with_devices=True)
mu0 = cpu0.mu
def ru(mu, a):
    try: return int.from_bytes(bytes(mu.mem_read(a, 4)), 'little')
    except Exception: return None
def rb(mu, a):
    try: return bytes(mu.mem_read(a, 1))[0]
    except Exception: return -1
SLOT = 77
t77 = TB + SLOT * ST
prio77 = rb(mu0, t77 + 0x3A)
obj77 = ru(mu0, t77 + 0x4C)
h77 = (obj77 - BASE_A) // 0x20 + 1 if (obj77 and BASE_A <= obj77 < BASE_A + 256 * 0x20) else -1
print('检查点：槽 %d 优先级=%d 等待对象=0x%08X 句柄=%d 掩码=0x%08X 模式=%d 状态=%d'
      % (SLOT, prio77, obj77 or 0, h77, ru(mu0, t77 + 0x54) or 0, ru(mu0, t77 + 0x58) or 0, rb(mu0, t77 + 0x3B)))
print('        就绪链桶（优先级 %d 的头）= 0x%08X' % (prio77, READY + prio77 * 8))
del cpu0; gc.collect()
cpu = Cpu(img, mode='strict', with_devices=True); cpu.timer_enable = True
mu = cpu.mu
def snap(tag):
    print('')
    print('  [%s] ins=%d t=%d' % (tag, cpu.ins, cpu.timer_ticks))
    print('    槽77 TCB: 状态=%d  +0x00=0x%08X +0x04=0x%08X  +0x4C=0x%08X  +0x54=0x%08X'
          % (rb(mu, t77 + 0x3B), ru(mu, t77 + 0x00) or 0, ru(mu, t77 + 0x04) or 0,
             ru(mu, t77 + 0x4C) or 0, ru(mu, t77 + 0x54) or 0))
    print('    对象 0x%08X: 等待链头 +0x00=0x%08X +0x04=0x%08X  位图 +0x1C=0x%08X'
          % (obj77, ru(mu, obj77 + 0x00) or 0, ru(mu, obj77 + 0x04) or 0, ru(mu, obj77 + 0x1C) or 0))
    print('    就绪桶 0x%08X: 头=0x%08X' % (READY + prio77 * 8, ru(mu, READY + prio77 * 8) or 0))
st = {'phase': 0, 't_seen': 0}
def on_wake(u, address, size, user):
    if st['phase'] != 0: return
    h = u.reg_read(UC_ARM_REG_R1) & 0xFFFFFFFF
    if h != h77: return
    if cpu.timer_ticks < 11240: return
    st['phase'] = 1
    st['t_seen'] = cpu.timer_ticks
    print('=== 捕获一次投递：句柄 %d 掩码 0x%08X (t=%d) ===' % (h, u.reg_read(UC_ARM_REG_R5) & 0xFFFFFFFF, cpu.timer_ticks))
    snap('投递前')
def on_ret(u, address, size, user):
    if st['phase'] != 1: return
    st['phase'] = 2
    snap('唤醒核心返回后')
    u.emu_stop()
mu.hook_add(UC_HOOK_CODE, on_wake, begin=0x0212A810, end=0x0212A810)
mu.hook_add(UC_HOOK_CODE, on_ret, begin=0x0215203C, end=0x0215203C)
cpu._stop_reason = ''
cpu.run(entry=0x02000200, max_ins=1_150_000_000)
if st['phase'] == 0:
    print('没抓到（可能 t>=11240 之后没有该句柄的投递）')
elif st['phase'] == 1:
    print('只抓到投递前，返回点没命中（说明唤醒核心不是从 0x0215203C 返回的？）')
