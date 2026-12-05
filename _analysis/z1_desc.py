# -*- coding: utf-8 -*-
# Z：上传 API 被拒 —— dump 那一刻的描述符，并看是哪一条校验失败。
import sys, os, gc, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_CODE, UcError
from unicorn.arm_const import (UC_ARM_REG_CPSR, UC_ARM_REG_SP, UC_ARM_REG_LR,
                               UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2,
                               UC_ARM_REG_R3, UC_ARM_REG_PC)
from k3ii.engine import snapshot as S
IMG = os.path.join(here, 'p0_image.bin')
SNAP = os.path.join(root, '_checkpoints', 'boot.k3s')
SENT = 0x40BFF000; SCRATCH, SCRATCH_SZ = 0x0F000000, 0x10000
OBJ67_10 = 0x40BBDBC8; SIB = 0x40B62868
CHECKS = [(0x024F41B8, 'r5!=0'), (0x024F41C8, 'r7<=3'), (0x024F41D0, 'sb!=0'),
          (0x024F41D8, '[sp+0x58]!=0'), (0x024F41E4, '[r5]!=0'),
          (0x024F41F4, '[[r5]]==0x6C'), (0x024F41FC, '[r5+4]!=0'),
          (0x024F420C, '[[r5+4]]==0x7C'), (0x024F4214, '[r5+8]!=0')]
def u32(mu, a):
    try: return int.from_bytes(bytes(mu.mem_read(a, 4)), 'little')
    except Exception: return -1
img = open(IMG, 'rb').read()
cpu, _ = S.restore(img, S.read(SNAP), mode='strict', with_devices=True)
mu = cpu.mu; cpu.timer_enable = True
try: mu.mem_read(SCRATCH, 4)
except Exception: mu.mem_map(SCRATCH, SCRATCH_SZ)
mu.mem_write(SENT, (0xEAFFFFFE).to_bytes(4, 'little'))
cpu._stop_reason = ''; cpu.resume(cpu.ins + 200_000)
mu.mem_write(OBJ67_10, SIB.to_bytes(4, 'little'))
state = {'desc': None, 'sp': None, 'seen': []}
def on_entry(u, a, sz, user):
    if state['desc'] is not None: return
    state['desc'] = u.reg_read(UC_ARM_REG_R1) & 0xFFFFFFFF
    state['sp'] = u.reg_read(UC_ARM_REG_SP)
    state['args'] = [u.reg_read(r) & 0xFFFFFFFF for r in
                     (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3)]
mu.hook_add(UC_HOOK_CODE, on_entry, begin=0x024F41A8, end=0x024F41A8)
def mk(name):
    def f(u, a, sz, user):
        state['seen'].append((name, u.reg_read(UC_ARM_REG_R0) & 0xFFFFFFFF,
                              u.reg_read(UC_ARM_REG_R1) & 0xFFFFFFFF,
                              u.reg_read(UC_ARM_REG_R2) & 0xFFFFFFFF,
                              u.reg_read(UC_ARM_REG_R3) & 0xFFFFFFFF))
    return f
for a, n in CHECKS:
    mu.hook_add(UC_HOOK_CODE, mk(n), begin=a, end=a)
def invoke2(a0, a1, limit):
    ok = {'s': False}
    def hook(u, a, sz, user):
        if a == SENT: ok['s'] = True; u.emu_stop()
    h = mu.hook_add(UC_HOOK_CODE, hook)
    c0 = mu.reg_read(UC_ARM_REG_CPSR); s0 = mu.reg_read(UC_ARM_REG_SP)
    l0 = mu.reg_read(UC_ARM_REG_LR); p0 = mu.reg_read(UC_ARM_REG_PC)
    cpu._pending_irq = None; cpu._irq_due = False; cpu._due_irq = None; cpu._wfi_resume = None
    t0 = cpu.timer_enable; cpu.timer_enable = False
    mu.reg_write(UC_ARM_REG_CPSR, (c0 & ~0x1F) | 0x13 | 0xC0)
    mu.reg_write(UC_ARM_REG_LR, SENT); mu.reg_write(UC_ARM_REG_SP, SCRATCH + SCRATCH_SZ - 0x10)
    mu.reg_write(UC_ARM_REG_R0, a0); mu.reg_write(UC_ARM_REG_R1, a1)
    try: cpu.run(entry=0x0212A6E0, max_ins=cpu.ins + limit)
    except UcError: pass
    finally:
        mu.hook_del(h)
        mu.reg_write(UC_ARM_REG_CPSR, c0); mu.reg_write(UC_ARM_REG_SP, s0)
        mu.reg_write(UC_ARM_REG_LR, l0); mu.reg_write(UC_ARM_REG_PC, p0)
        cpu.timer_enable = t0; cpu._stop_reason = ''
    return ok
invoke2(107, 0x01, 200_000)
cpu.timer_enable = True; cpu._stop_reason = ''
try: cpu.run(entry=mu.reg_read(UC_ARM_REG_PC), max_ins=cpu.ins + 2_000_000)
except UcError: pass
print('入口参数 r0..r3 = %s' % ['0x%08X' % x for x in state['args']])
print('描述符 r5 = 0x%08X   入口 sp = 0x%08X' % (state['desc'] or 0, state['sp'] or 0))
print('')
print('依次到达的校验点（名字, r0..r3）：')
for name, r0, r1, r2, r3 in state['seen']:
    print('   %-16s r0=0x%08X r1=0x%08X r2=0x%08X r3=0x%08X' % (name, r0, r1, r2, r3))
d = state['desc']
if d:
    print('')
    print('描述符内容（前 8 个字）：')
    for k in range(0, 0x20, 4):
        print('   [0x%08X+0x%02X] = 0x%08X' % (d, k, u32(mu, d + k)))
    for k in (0, 4):
        p = u32(mu, d + k)
        if 0x40000000 <= p < 0x40C00000 or 0x02000000 <= p < 0x03010000:
            print('   子结构 [%d] = 0x%08X，其首字 = 0x%08X（期望 0x%02X）'
                  % (k, p, u32(mu, p), 0x6C if k == 0 else 0x7C))
