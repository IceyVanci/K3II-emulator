# -*- coding: utf-8 -*-
# M5-G1：在**任务上下文**里替固件调用 init 0x024F3100 + setmode 0x024F320C，看门禁是否全通
import sys, os, struct, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE, UcError
from unicorn.arm_const import *
from k3ii.engine import snapshot as S
IMG = os.path.join(here,'p0_image.bin'); SNAP = os.path.join(root,'_checkpoints','boot.k3s')
SCRATCH, SCRATCH_SZ = 0x0F000000, 0x10000
STUB = SCRATCH + 0x7FF0
CFG = SCRATCH + 0x2000
INIT = 0x024F3100; SETMODE = 0x024F320C; PUMP = 0x024F4ABC; LAYER = 0x024F4D14
STATE = 0x4041E878; CAP = 0x4041E8D0
OBJ67_18 = 0x40BBDBC8; SIB = 0x40B62868
REGS = [UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3, UC_ARM_REG_R4,
        UC_ARM_REG_R5, UC_ARM_REG_R6, UC_ARM_REG_R7, UC_ARM_REG_R8, UC_ARM_REG_R9,
        UC_ARM_REG_R10, UC_ARM_REG_R11, UC_ARM_REG_R12, UC_ARM_REG_SP, UC_ARM_REG_LR,
        UC_ARM_REG_PC, UC_ARM_REG_CPSR]
BUSY = {'v': False}
def call_in_context(uc, cpu, fn, r0, r1, limit=120_000):
    '在**当前**上下文里直调一个固件函数（不改 SP/CPSR，只临时换 LR/PC）';
    BUSY['v'] = True
    saved = [uc.reg_read(r) for r in REGS]
    cpsr = uc.reg_read(UC_ARM_REG_CPSR); sp = uc.reg_read(UC_ARM_REG_SP)
    uc.reg_write(UC_ARM_REG_LR, STUB)
    uc.reg_write(UC_ARM_REG_R0, r0); uc.reg_write(UC_ARM_REG_R1, r1)
    uc.reg_write(UC_ARM_REG_R2, 0); uc.reg_write(UC_ARM_REG_R3, 0)
    ret = None
    try:
        cpu.run(entry=fn, max_ins=cpu.ins + limit)
        ret = uc.reg_read(UC_ARM_REG_R0)
    except UcError as e:
        ret = None
    finally:
        for r, v in zip(REGS, saved):
            uc.reg_write(r, v)
        BUSY['v'] = False
    return ret
def u32(uc, a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),'little')
    except Exception: return None
def main():
    cpu,_ = S.restore(open(IMG,'rb').read(), S.read(SNAP), mode='strict', with_devices=True)
    uc = cpu.mu; cpu.timer_enable = True
    try: uc.mem_read(SCRATCH,4)
    except Exception: uc.mem_map(SCRATCH, SCRATCH_SZ)
    uc.mem_write(STUB, (0xEAFFFFFE).to_bytes(4,'little'))
    cpu.resume(cpu.ins + 200_000)
    # 配置块（1280x720, 格式 0）
    words = [0, 0, 0, 1280, 720, 0, 0, 1280, 720]
    uc.mem_write(CFG, b''.join(struct.pack('<I', x) for x in words))
    log = []
    armed = {'n': 0}
    calls = collections.Counter(); commits = {'n': 0}; dpuw = collections.Counter()
    def on_code(u, addr, size, user):
        if BUSY['v']:
            return
        if addr == PUMP and armed['n'] < 1:
            armed['n'] += 1
            sp_here = u.reg_read(UC_ARM_REG_SP)
            mode = u.reg_read(UC_ARM_REG_CPSR) & 0x1F
            r_init = call_in_context(u, cpu, INIT, 0, 0)
            log.append('任务上下文(模式 0x%02X, sp=%08X) 里 init -> %s' %
                       (mode, sp_here, ('%08X' % r_init) if r_init is not None else 'None'))
            log.append('  init 后 state = %s / %s' % (fmt(u32(u, STATE)), fmt(u32(u, STATE+4))))
            r_sm = call_in_context(u, cpu, SETMODE, 0, CFG)
            log.append('  setmode -> %s' % (('%08X' % r_sm) if r_sm is not None else 'None'))
            log.append('  setmode 后 能力 = %s / %s' % (fmt(u32(u, CAP)), fmt(u32(u, CAP+4))))
    def fmt(v):
        return 'None' if v is None else '%08X' % v
    def hw(u, a, address, size, value, user):
        if 0x20800000 <= address < 0x20830000:
            dpuw[address] += 1
            if address == 0x2080001C:
                commits['n'] += 1
    for t in (INIT, SETMODE, LAYER):
        def mk(tt):
            def f(u, a, sz, user):
                calls[tt] += 1
            return f
        uc.hook_add(UC_HOOK_CODE, mk(t), None, t, t)
    uc.hook_add(UC_HOOK_CODE, on_code, None, PUMP, PUMP)
    uc.hook_add(UC_HOOK_MEM_WRITE, hw, None, 0x20800000, 0x2082FFFF)
    uc.mem_write(OBJ67_18, SIB.to_bytes(4,'little'))
    # 在干净上下文里投递 107/0x01（和之前的实验一致）
    SENT = 0x40BFF000
    uc.mem_write(SENT, (0xEAFFFFFE).to_bytes(4,'little'))
    saved = [uc.reg_read(r) for r in REGS]
    c0 = uc.reg_read(UC_ARM_REG_CPSR); s0 = uc.reg_read(UC_ARM_REG_SP)
    cpu._pending_irq=None; cpu._irq_due=False; cpu._due_irq=None; cpu._wfi_resume=None
    t0 = cpu.timer_enable; cpu.timer_enable = False
    uc.reg_write(UC_ARM_REG_CPSR, (c0 & ~0x1F) | 0x13 | 0xC0)
    uc.reg_write(UC_ARM_REG_LR, SENT); uc.reg_write(UC_ARM_REG_SP, SCRATCH + 0x3000)
    uc.reg_write(UC_ARM_REG_R0, 107); uc.reg_write(UC_ARM_REG_R1, 0x01)
    try:
        cpu.run(entry=0x0212A6E0, max_ins=cpu.ins + 200_000)
    except UcError:
        pass
    for r, v in zip(REGS, saved):
        uc.reg_write(r, v)
    cpu.timer_enable = True; cpu._stop_reason = ''
    try:
        cpu.run(entry=uc.reg_read(UC_ARM_REG_PC), max_ins=cpu.ins + 600_000)
    except UcError:
        pass
    frames = 0
    for d in cpu.router.devices:
        if hasattr(d,'frames'):
            frames = len(d.frames); break
    print('=== 注入结果 ===')
    for ln in log:
        print('  ' + ln)
    print('  调用计数: init=%d setmode=%d layer=%d' % (calls[INIT], calls[SETMODE], calls[LAYER]))
    print('  DPU 写 %d 条，提交 %d 次，帧 %d 个' % (sum(dpuw.values()), commits['n'], frames))
    print('  末态: state=%s/%s 能力=%s/%s' % (fmt(u32(uc, STATE)), fmt(u32(uc, STATE+4)), fmt(u32(uc, CAP)), fmt(u32(uc, CAP+4))))
    top = dpuw.most_common(8)
    for addr, n in top:
        print('    %08X x%d' % (addr, n))
main()
