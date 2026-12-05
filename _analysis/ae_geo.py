# -*- coding: utf-8 -*-
# AE：几何子结构 0x40BBDBE0（= 上下文对象 0x40BBDBB0 的 +0x30）整场被谁写过？
import sys, os, gc, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE, UcError
from unicorn.arm_const import (UC_ARM_REG_CPSR, UC_ARM_REG_SP, UC_ARM_REG_LR,
                               UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_PC)
from k3ii.engine import snapshot as S
from k3ii.engine.cpu import Cpu
IMG = os.path.join(here, 'p0_image.bin')
SNAP = os.path.join(root, '_checkpoints', 'boot.k3s')
SENT = 0x40BFF000; SCRATCH, SCRATCH_SZ = 0x0F000000, 0x10000
OBJ67_10 = 0x40BBDBC8; SIB = 0x40B62868
GEO = 0x40BBDBE0
print('=== 场景 1：整场启动 ===')
img = open(IMG, 'rb').read()
cpu = Cpu(img, mode='strict', with_devices=True); cpu.timer_enable = True
recs = []
def on_w(u, a_, address, size, value, user):
    if len(recs) < 30:
        recs.append((cpu.ins, cpu.timer_ticks, u.reg_read(UC_ARM_REG_PC),
                     address - GEO, value & 0xFFFFFFFF, size))
cpu.mu.hook_add(UC_HOOK_MEM_WRITE, on_w, begin=GEO, end=GEO + 0x1F)
cpu._stop_reason = ''
cpu.run(entry=0x02000200, max_ins=1_150_000_000)
print('整场启动里几何子结构被写 %d 次' % len(recs))
for ins, t, pc, off, v, sz in recs:
    print('   ins=%-11d t=%-6d pc=0x%08X +0x%02X = 0x%08X (%d 字节)' % (ins, t, pc, off, v, sz))
del cpu; gc.collect()
print('')
print('=== 场景 2：唤醒槽 67 之后 ===')
cpu, _ = S.restore(img, S.read(SNAP), mode='strict', with_devices=True)
mu = cpu.mu; cpu.timer_enable = True
try: mu.mem_read(SCRATCH, 4)
except Exception: mu.mem_map(SCRATCH, SCRATCH_SZ)
mu.mem_write(SENT, (0xEAFFFFFE).to_bytes(4, 'little'))
cpu._stop_reason = ''; cpu.resume(cpu.ins + 200_000)
mu.mem_write(OBJ67_10, SIB.to_bytes(4, 'little'))
recs2 = []
def on_w2(u, a_, address, size, value, user):
    if len(recs2) < 30:
        recs2.append((cpu.ins, cpu.timer_ticks, u.reg_read(UC_ARM_REG_PC),
                      address - GEO, value & 0xFFFFFFFF, size))
mu.hook_add(UC_HOOK_MEM_WRITE, on_w2, begin=GEO, end=GEO + 0x1F)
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
invoke2(107, 0x01, 200_000)
cpu.timer_enable = True; cpu._stop_reason = ''
try: cpu.run(entry=mu.reg_read(UC_ARM_REG_PC), max_ins=cpu.ins + 5_000_000)
except UcError: pass
print('唤醒后 500 万条里被写 %d 次' % len(recs2))
for ins, t, pc, off, v, sz in recs2:
    print('   ins=%-11d t=%-6d pc=0x%08X +0x%02X = 0x%08X (%d 字节)' % (ins, t, pc, off, v, sz))
