# -*- coding: utf-8 -*-
# M5-F1：逐个事件位投递，看哪个位能让显示任务走到 init / setmode / 上传
import sys, os, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE, UcError
from unicorn.arm_const import *
from k3ii.engine import snapshot as S
IMG = os.path.join(here,'p0_image.bin'); SNAP = os.path.join(root,'_checkpoints','boot.k3s')
SENT = 0x40BFF000; SCRATCH, SCRATCH_SZ = 0x0F000000, 0x10000
INIT = 0x024F3100; SETMODE = 0x024F320C; PUMP = 0x024F4ABC
LAYER = 0x024F4D14; DRV = 0x024F41A8; API = 0x024B73C0
STATE = 0x4041E878; CAP = 0x4041E8D0
NAMES = {INIT:'init', SETMODE:'setmode', PUMP:'pump', LAYER:'layer_upload',
         DRV:'drv_upload', API:'api_upload'}
def u32(mu, a):
    try: return int.from_bytes(bytes(mu.mem_read(a,4)),'little')
    except Exception: return None
def call1(mu, cpu, fn, r0, r1, limit=200_000):
    ok = {'ret': False}
    def hook(u, a, sz, user):
        if a == SENT: ok['ret'] = True; u.emu_stop()
    h = mu.hook_add(UC_HOOK_CODE, hook)
    c0 = mu.reg_read(UC_ARM_REG_CPSR); s0 = mu.reg_read(UC_ARM_REG_SP)
    l0 = mu.reg_read(UC_ARM_REG_LR); p0 = mu.reg_read(UC_ARM_REG_PC)
    cpu._pending_irq=None; cpu._irq_due=False; cpu._due_irq=None; cpu._wfi_resume=None
    t0 = cpu.timer_enable; cpu.timer_enable = False
    mu.reg_write(UC_ARM_REG_CPSR, (c0 & ~0x1F) | 0x13 | 0xC0)
    mu.reg_write(UC_ARM_REG_LR, SENT); mu.reg_write(UC_ARM_REG_SP, SCRATCH+0x3000)
    mu.reg_write(UC_ARM_REG_R0, r0); mu.reg_write(UC_ARM_REG_R1, r1)
    ret = None
    try:
        cpu.run(entry=fn, max_ins=cpu.ins + limit)
        if ok['ret']: ret = mu.reg_read(UC_ARM_REG_R0)
    except UcError as e:
        pass
    finally:
        mu.hook_del(h)
        mu.reg_write(UC_ARM_REG_CPSR, c0); mu.reg_write(UC_ARM_REG_SP, s0)
        mu.reg_write(UC_ARM_REG_LR, l0); mu.reg_write(UC_ARM_REG_PC, p0)
        cpu.timer_enable = t0; cpu._stop_reason = ''
    return ok['ret'], ret
def case(handle, bit, run_ins=400_000):
    cpu,_ = S.restore(open(IMG,'rb').read(), S.read(SNAP), mode='strict', with_devices=True)
    mu = cpu.mu; cpu.timer_enable = True
    try: mu.mem_read(SCRATCH,4)
    except Exception: mu.mem_map(SCRATCH, SCRATCH_SZ)
    mu.mem_write(SENT, (0xEAFFFFFE).to_bytes(4,'little'))
    cpu._stop_reason=''; cpu.resume(cpu.ins + 200_000)
    hits = collections.Counter(); commits = {'n':0}; dpuw = {'n':0}
    targets = (INIT, SETMODE, PUMP, LAYER, DRV, API)
    for t in targets:
        def mk(tt):
            def f(u, a, sz, user):
                hits[tt] += 1
            return f
        mu.hook_add(UC_HOOK_CODE, mk(t), None, t, t)
    def hw(u, a, address, size, value, user):
        if 0x20800000 <= address < 0x20830000:
            dpuw['n'] += 1
            if address == 0x2080001C: commits['n'] += 1
    mu.hook_add(UC_HOOK_MEM_WRITE, hw, None, 0x20800000, 0x2082FFFF)
    if handle is not None:
        call1(mu, cpu, 0x0212A6E0, handle, bit)
    cpu.timer_enable = True; cpu._stop_reason = ''
    try: cpu.run(entry=mu.reg_read(UC_ARM_REG_PC), max_ins=cpu.ins + run_ins)
    except UcError: pass
    frames = 0
    for d in cpu.router.devices:
        if hasattr(d,'frames'): frames = len(d.frames); break
    st = '%08X/%08X' % (u32(mu, STATE) or 0, u32(mu, STATE+4) or 0)
    cap = '%08X/%08X' % (u32(mu, CAP) or 0, u32(mu, CAP+4) or 0)
    tag = 'control' if handle is None else '(%d,0x%02X)' % (handle, bit)
    parts = ' '.join('%s=%d' % (NAMES[t], hits[t]) for t in targets if hits[t])
    print('%-14s state=%s cap=%s commits=%d dpu=%d frames=%d | %s' %
          (tag, st, cap, commits['n'], dpuw['n'], frames, parts or '-'))
print('=== 事件位扫描（每例 40 万条）===')
case(None, 0)
for h, b in ((107,0x01),(107,0x02),(107,0x04),(107,0x08),(106,0x01),(105,0x04),(104,0x01)):
    case(h, b)
