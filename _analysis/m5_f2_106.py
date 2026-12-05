# -*- coding: utf-8 -*-
# M5-F2：handle 106 / bit 0x01 唤醒后，DPU 写是谁写的、写到哪
import sys, os, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE, UcError
from unicorn.arm_const import *
from k3ii.engine import snapshot as S
IMG = os.path.join(here,'p0_image.bin'); SNAP = os.path.join(root,'_checkpoints','boot.k3s')
SENT = 0x40BFF000; SCRATCH, SCRATCH_SZ = 0x0F000000, 0x10000
def call1(mu, cpu, fn, r0, r1, limit=200_000):
    ok = {'ret': False}
    def hook(u, a, sz, user):
        if a == SENT:
            ok['ret'] = True; u.emu_stop()
    h = mu.hook_add(UC_HOOK_CODE, hook)
    c0 = mu.reg_read(UC_ARM_REG_CPSR); s0 = mu.reg_read(UC_ARM_REG_SP)
    l0 = mu.reg_read(UC_ARM_REG_LR); p0 = mu.reg_read(UC_ARM_REG_PC)
    cpu._pending_irq=None; cpu._irq_due=False; cpu._due_irq=None; cpu._wfi_resume=None
    t0 = cpu.timer_enable; cpu.timer_enable = False
    mu.reg_write(UC_ARM_REG_CPSR, (c0 & ~0x1F) | 0x13 | 0xC0)
    mu.reg_write(UC_ARM_REG_LR, SENT); mu.reg_write(UC_ARM_REG_SP, SCRATCH+0x3000)
    mu.reg_write(UC_ARM_REG_R0, r0); mu.reg_write(UC_ARM_REG_R1, r1)
    try:
        cpu.run(entry=fn, max_ins=cpu.ins + limit)
    except UcError:
        pass
    finally:
        mu.hook_del(h)
        mu.reg_write(UC_ARM_REG_CPSR, c0); mu.reg_write(UC_ARM_REG_SP, s0)
        mu.reg_write(UC_ARM_REG_LR, l0); mu.reg_write(UC_ARM_REG_PC, p0)
        cpu.timer_enable = t0; cpu._stop_reason = ''
def case(handle, bit, run_ins=400_000):
    cpu,_ = S.restore(open(IMG,'rb').read(), S.read(SNAP), mode='strict', with_devices=True)
    mu = cpu.mu; cpu.timer_enable = True
    try:
        mu.mem_read(SCRATCH,4)
    except Exception:
        mu.mem_map(SCRATCH, SCRATCH_SZ)
    mu.mem_write(SENT, (0xEAFFFFFE).to_bytes(4,'little'))
    cpu._stop_reason=''; cpu.resume(cpu.ins + 200_000)
    w = collections.Counter()
    first = []
    def hw(u, a, address, size, value, user):
        if 0x20800000 <= address < 0x20830000:
            pc = u.reg_read(UC_ARM_REG_PC)
            w[(pc, address)] += 1
            if len(first) < 20:
                first.append((pc, address, value & 0xFFFFFFFF, cpu.ins))
    mu.hook_add(UC_HOOK_MEM_WRITE, hw, None, 0x20800000, 0x2082FFFF)
    call1(mu, cpu, 0x0212A6E0, handle, bit)
    cpu.timer_enable = True; cpu._stop_reason = ''
    try:
        cpu.run(entry=mu.reg_read(UC_ARM_REG_PC), max_ins=cpu.ins + run_ins)
    except UcError:
        pass
    print('== handle %d bit 0x%02X ==' % (handle, bit))
    print('  不同 (pc,addr) 组合 %d，总写 %d' % (len(w), sum(w.values())))
    for (pc, addr), n in w.most_common(14):
        print('   pc=%08X -> %08X  n=%d' % (pc, addr, n))
    print('  前 12 条：')
    for pc, addr, val, ins in first[:12]:
        print('   ins=%-8d pc=%08X %08X <= %08X' % (ins, pc, addr, val))
case(106, 0x01)
case(107, 0x01)
