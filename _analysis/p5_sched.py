# -*- coding: utf-8 -*-
# P5：唤醒槽 65 之后，调度器到底派发了谁？—— 钩 0x0213EE98（切换例程），记录 sb 指向的 TCB。
import sys, os, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE, UcError
from unicorn.arm_const import (UC_ARM_REG_CPSR, UC_ARM_REG_SP, UC_ARM_REG_LR,
                               UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_PC)
from k3ii.engine import snapshot as S
IMG = os.path.join(here, 'p0_image.bin')
SNAP = os.path.join(root, '_checkpoints', 'boot.k3s')
TB, ST = 0x409F8008, 0xF0
SENT = 0x40BFF000
SCRATCH, SCRATCH_SZ = 0x0F000000, 0x10000
SB = 9   # UC_ARM_REG_SB（r9）实测 id
def u8(mu, a):
    try: return bytes(mu.mem_read(a, 1))[0]
    except Exception: return -1
def invoke(mu, cpu, entry, args, limit):
    ok = {'s': False}
    def hook(u, a, size, user):
        if a == SENT: ok['s'] = True; u.emu_stop()
    h = mu.hook_add(UC_HOOK_CODE, hook)
    c0 = mu.reg_read(UC_ARM_REG_CPSR); s0 = mu.reg_read(UC_ARM_REG_SP)
    l0 = mu.reg_read(UC_ARM_REG_LR); p0 = mu.reg_read(UC_ARM_REG_PC)
    cpu._pending_irq = None; cpu._irq_due = False; cpu._due_irq = None; cpu._wfi_resume = None
    t0 = cpu.timer_enable; cpu.timer_enable = False
    mu.reg_write(UC_ARM_REG_CPSR, (c0 & ~0x1F) | 0x13 | 0xC0)
    mu.reg_write(UC_ARM_REG_LR, SENT); mu.reg_write(UC_ARM_REG_SP, SCRATCH + SCRATCH_SZ - 0x10)
    mu.reg_write(UC_ARM_REG_R0, args[0]); mu.reg_write(UC_ARM_REG_R1, args[1])
    try: cpu.run(entry=entry, max_ins=cpu.ins + limit)
    except UcError as e: ok['e'] = str(e)
    finally:
        mu.hook_del(h)
        mu.reg_write(UC_ARM_REG_CPSR, c0); mu.reg_write(UC_ARM_REG_SP, s0)
        mu.reg_write(UC_ARM_REG_LR, l0); mu.reg_write(UC_ARM_REG_PC, p0)
        cpu.timer_enable = t0; cpu._stop_reason = ''
    return ok
img = open(IMG, 'rb').read()
cpu, _ = S.restore(img, S.read(SNAP), mode='strict', with_devices=True)
mu = cpu.mu; cpu.timer_enable = True
try: mu.mem_read(SCRATCH, 4)
except Exception: mu.mem_map(SCRATCH, SCRATCH_SZ)
mu.mem_write(SENT, (0xEAFFFFFE).to_bytes(4, 'little'))
cpu._stop_reason = ''; cpu.resume(cpu.ins + 200_000)
disp = collections.Counter()
first = {}
def on_sw(u, address, size, user):
    sb = u.reg_read(SB)
    off = (sb & 0xFFFFFFFF) - TB
    if 0 <= off < 96 * ST and off % ST == 0:
        slot = off // ST
        disp[slot] += 1
        first.setdefault(slot, cpu.ins)
mu.hook_add(UC_HOOK_CODE, on_sw, begin=0x0213EE98, end=0x0213EE98)
r = invoke(mu, cpu, 0x0212A6E0, [105, 0x04], 200_000)
print('唤醒槽 65 到达哨兵 =', r.get('s'), r.get('e') or '')
cpu.timer_enable = True; cpu._stop_reason = ''
cpu.resume(cpu.ins + 2_000_000)
print('')
print('2M 条内被派发的槽（按次数）：')
for s, n in disp.most_common(20):
    print('   槽 %2d  %4d 次  首次 ins=%d' % (s, n, first[s]))
print('')
print('槽 65 的状态 =', u8(mu, TB + 65 * ST + 0x3B), ' 被派发次数 =', disp.get(65, 0))
print('槽 19 的状态 =', u8(mu, TB + 19 * ST + 0x3B), ' 被派发次数 =', disp.get(19, 0))
