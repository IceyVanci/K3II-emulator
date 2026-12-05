# -*- coding: utf-8 -*-
# P15：**探针**（不是模型）—— 把槽 67 上下文对象 +0x10 手工填上一个邻居子对象，
#      看上传路径能不能继续、会不会出帧。目的是回答「这一个空字段是不是唯一阻塞点」。
import sys, os, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE, UC_HOOK_MEM_READ, UcError
from unicorn.arm_const import (UC_ARM_REG_CPSR, UC_ARM_REG_SP, UC_ARM_REG_LR,
                               UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_PC)
from k3ii.engine import snapshot as S
IMG = os.path.join(here, 'p0_image.bin')
SNAP = os.path.join(root, '_checkpoints', 'boot.k3s')
OBJ10 = 0x40BBDBC8          # 槽 67 上下文对象 +0x10
SIB14 = 0x40B627D0          # 邻居 +0x14 的子对象
SIB18 = 0x40B62868          # 邻居 +0x18 的子对象
SENT = 0x40BFF000; SCRATCH, SCRATCH_SZ = 0x0F000000, 0x10000
API = {0x024F4D14: 'upload', 0x024F4050: 'present', 0x024F41A8: 'dpu41A8',
       0x024B73C0: 'api_upload', 0x024B72C4: 'api_present' }
DPU_LO, DPU_HI = 0x20800000, 0x20830000
def u32(mu, a):
    try: return int.from_bytes(bytes(mu.mem_read(a, 4)), 'little')
    except Exception: return None
def run(which):
    img = open(IMG, 'rb').read()
    cpu, _ = S.restore(img, S.read(SNAP), mode='strict', with_devices=True)
    mu = cpu.mu; cpu.timer_enable = True
    try: mu.mem_read(SCRATCH, 4)
    except Exception: mu.mem_map(SCRATCH, SCRATCH_SZ)
    mu.mem_write(SENT, (0xEAFFFFFE).to_bytes(4, 'little'))
    cpu._stop_reason = ''; cpu.resume(cpu.ins + 200_000)
    if which is not None:
        mu.mem_write(OBJ10, which.to_bytes(4, 'little'))
    api = collections.Counter(); dpu = {'n': 0}
    hist = collections.Counter()
    def on_api(u, address, size, user): api[API[address]] += 1
    for a in API: mu.hook_add(UC_HOOK_CODE, on_api, begin=a, end=a)
    def on_w(u, a_, address, size, value, user):
        if DPU_LO <= address < DPU_HI:
            dpu['n'] += 1
            hist[address] += 1
    mu.hook_add(UC_HOOK_MEM_WRITE, on_w)
    rd = collections.Counter(); rdval = {}; rpc = {}
    def on_r(u, a_, address, size, value, user):
        if DPU_LO <= address < DPU_HI:
            rd[address] += 1
            # unicorn 的读钩子里 value 参数恒为 0，必须自己再读一次内存
            try: rdval[address] = int.from_bytes(bytes(u.mem_read(address & ~3, 4)), 'little')
            except Exception: rdval[address] = -1
            rpc.setdefault(address, u.reg_read(UC_ARM_REG_PC))
    mu.hook_add(UC_HOOK_MEM_READ, on_r)
    # 唤醒槽 67
    h = mu.hook_add(UC_HOOK_CODE, lambda u, a, s, x: u.emu_stop() if a == SENT else None)
    c0 = mu.reg_read(UC_ARM_REG_CPSR); s0 = mu.reg_read(UC_ARM_REG_SP)
    l0 = mu.reg_read(UC_ARM_REG_LR); p0 = mu.reg_read(UC_ARM_REG_PC)
    cpu._pending_irq = None; cpu._irq_due = False; cpu._due_irq = None; cpu._wfi_resume = None
    cpu.timer_enable = False
    mu.reg_write(UC_ARM_REG_CPSR, (c0 & ~0x1F) | 0x13 | 0xC0)
    mu.reg_write(UC_ARM_REG_LR, SENT); mu.reg_write(UC_ARM_REG_SP, SCRATCH + SCRATCH_SZ - 0x10)
    mu.reg_write(UC_ARM_REG_R0, 107); mu.reg_write(UC_ARM_REG_R1, 1)
    try: cpu.run(entry=0x0212A6E0, max_ins=cpu.ins + 200_000)
    finally:
        mu.hook_del(h)
        mu.reg_write(UC_ARM_REG_CPSR, c0); mu.reg_write(UC_ARM_REG_SP, s0)
        mu.reg_write(UC_ARM_REG_LR, l0); mu.reg_write(UC_ARM_REG_PC, p0)
        cpu.timer_enable = True; cpu._stop_reason = ''
    try: cpu.run(entry=mu.reg_read(UC_ARM_REG_PC), max_ins=cpu.ins + 3_000_000)
    except UcError as e: print('   UcError:', e)
    frames = cap = None
    for d in cpu.router.devices:
        if hasattr(d, 'frames') and hasattr(d, 'capture'):
            frames, cap = len(d.frames), len(d.capture); break
    print('   注入值 %-12s api=%s dpu写=%d frames=%s capture=%s 最终PC=0x%08X'
          % ('0x%08X' % which if which else '(不动)',
             dict(api), dpu['n'], frames, cap, mu.reg_read(UC_ARM_REG_PC)))
    if hist:
        print('      DPU 写分布（前 8）: %s' % [(('0x%08X' % a), n) for a, n in hist.most_common(8)])
    if rd:
        print('      DPU 读 %d 次，前 8: %s' % (sum(rd.values()),
              [(('0x%08X' % a), n, 'last=0x%08X' % rdval[a], 'pc=0x%08X' % rpc[a])
               for a, n in rd.most_common(8)]))
    del cpu
    import gc; gc.collect()
print('探针：手工填 槽67 上下文对象 +0x10，看上传路径能否继续')
run(SIB18)
