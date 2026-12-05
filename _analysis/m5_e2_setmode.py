# -*- coding: utf-8 -*-
# M5-E2：调用显示模式设置函数 0x024F320C（合成 cfg），看能力是否被填、上传链是否前进
import sys, os, struct, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE, UcError
from unicorn.arm_const import *
from k3ii.engine import snapshot as S
IMG = os.path.join(here,'p0_image.bin'); SNAP = os.path.join(root,'_checkpoints','boot.k3s')
SENT = 0x40BFF000; SCRATCH, SCRATCH_SZ = 0x0F000000, 0x10000
CFG = SCRATCH + 0x2000
OBJ67_18 = 0x40BBDBC8; SIB = 0x40B62868
SETMODE = 0x024F320C; CAP = 0x4041E8D0
API = 0x024B73C0; DRV = 0x024F41A8; LAYER = 0x024F4D14
def u32(mu, a):
    try: return int.from_bytes(bytes(mu.mem_read(a,4)),'little')
    except Exception: return None
def build_cfg(mu, w, h, fmt, flag):
    words = [0]*9
    words[0] = 0
    words[1] = fmt          # +4  格式 0..7
    words[2] = 0            # +8  0..4
    words[3] = w            # +0xC 宽 0x80..0x2800 偶数
    words[4] = h            # +0x10 高 0x80..0x2000
    words[5] = 0            # +0x14 偶数
    words[6] = 0            # +0x18
    words[7] = w            # +0x1C 偶数（窗口宽）
    words[8] = h            # +0x20（窗口高）
    mu.mem_write(CFG, b''.join(struct.pack('<I', x) for x in words))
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
    mu.reg_write(UC_ARM_REG_R2, 0); mu.reg_write(UC_ARM_REG_R3, 0)
    ret = None
    try:
        cpu.run(entry=fn, max_ins=cpu.ins + limit)
        if ok['ret']: ret = mu.reg_read(UC_ARM_REG_R0)
    except UcError as e:
        print('    UcError', e)
    finally:
        mu.hook_del(h)
        mu.reg_write(UC_ARM_REG_CPSR, c0); mu.reg_write(UC_ARM_REG_SP, s0)
        mu.reg_write(UC_ARM_REG_LR, l0); mu.reg_write(UC_ARM_REG_PC, p0)
        cpu.timer_enable = t0; cpu._stop_reason = ''
    return ok['ret'], ret
def case(label, do_setmode):
    img = open(IMG,'rb').read()
    cpu,_ = S.restore(img, S.read(SNAP), mode='strict', with_devices=True)
    mu = cpu.mu; cpu.timer_enable = True
    try: mu.mem_read(SCRATCH,4)
    except Exception: mu.mem_map(SCRATCH, SCRATCH_SZ)
    mu.mem_write(SENT, (0xEAFFFFFE).to_bytes(4,'little'))
    cpu._stop_reason=''; cpu.resume(cpu.ins + 200_000)
    cap_before = (u32(mu, CAP), u32(mu, CAP+4))
    ret = None
    if do_setmode:
        build_cfg(mu, 1280, 720, 0, 0)
        ok, ret = call1(mu, cpu, SETMODE, 0, CFG)
        print('   setmode 返回=%s r0=%s' % (ok, '%08X'%ret if ret is not None else 'None'))
    cap_after = (u32(mu, CAP), u32(mu, CAP+4))
    print('   能力 %s -> %s' % (cap_before, cap_after))
    mu.mem_write(OBJ67_18, SIB.to_bytes(4,'little'))
    calls = collections.Counter(); commits = {'n':0}; dpu = collections.Counter()
    def hc(u, a, sz, user):
        if a == API: calls['api'] += 1
        elif a == DRV: calls['drv'] += 1
        elif a == LAYER: calls['layer'] += 1
    def hw(u, a, address, size, value, user):
        if 0x20800000 <= address < 0x20830000:
            dpu[address] += 1
            if address == 0x2080001C: commits['n'] += 1
    for a in (API, DRV, LAYER): mu.hook_add(UC_HOOK_CODE, hc, None, a, a)
    mu.hook_add(UC_HOOK_MEM_WRITE, hw, None, 0x20800000, 0x2082FFFF)
    ok2, _ = call1(mu, cpu, 0x0212A6E0, 107, 0x01)
    cpu.timer_enable = True; cpu._stop_reason = ''
    try: cpu.run(entry=mu.reg_read(UC_ARM_REG_PC), max_ins=cpu.ins + 400_000)
    except UcError as e: print('   UcError', e)
    frames = 0
    for d in cpu.router.devices:
        if hasattr(d,'frames'): frames = len(d.frames); break
    print('%-26s api=%d drv=%d layer=%d commits=%d dpu=%d frames=%d' %
          (label, calls['api'], calls['drv'], calls['layer'], commits['n'], sum(dpu.values()), frames))
case('对照（不设模式）', False)
case('先设模式 1280x720', True)
