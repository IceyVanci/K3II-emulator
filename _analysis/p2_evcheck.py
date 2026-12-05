# -*- coding: utf-8 -*-
# P2：逐个 event_set 之后，**立刻**检查对象位图与等待者状态（不在中间跑任何指令）。
import sys, os, json, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_CODE, UcError
from unicorn.arm_const import (UC_ARM_REG_CPSR, UC_ARM_REG_SP, UC_ARM_REG_LR,
                               UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_PC)
from k3ii.engine import snapshot as S
IMG = os.path.join(here, 'p0_image.bin')
SNAP = os.path.join(root, '_checkpoints', 'boot.k3s')
EVENT_SET = 0x0212A6E0
TB, ST = 0x409F8008, 0xF0
SENT = 0x40BFF000
SCRATCH, SCRATCH_SZ = 0x0F000000, 0x10000
TARGETS = [('65', 105, 0x04, 0x40A02508), ('66', 106, 0x01, 0x40A02528),
           ('67', 107, 0x01, 0x40A02548), ('69', 55, 0x01, 0x40A01EC8),
           ('73', 121, 0x0C, 0x40A02708)]
def u32(mu, a):
    try: return int.from_bytes(bytes(mu.mem_read(a, 4)), 'little')
    except Exception: return None
def u8(mu, a):
    try: return bytes(mu.mem_read(a, 1))[0]
    except Exception: return -1
def snap(mu, obj, slot):
    t = TB + slot * ST
    return dict(bitmap=u32(mu, obj + 0x1C), obj_id=u32(mu, obj + 0x08),
                head0=u32(mu, obj + 0x00), head4=u32(mu, obj + 0x04),
                state=u8(mu, t + 0x3B), mask=u32(mu, t + 0x54), mode=u32(mu, t + 0x58),
                tcbnode0=u32(mu, t + 0x00), tcbnode4=u32(mu, t + 0x04))
def invoke(uc, cpu, entry, args, limit):
    ok = {'sentinel': False}
    def hook(u, address, size, user):
        if address == SENT:
            ok['sentinel'] = True; u.emu_stop()
    h = uc.hook_add(UC_HOOK_CODE, hook)
    cpsr0 = uc.reg_read(UC_ARM_REG_CPSR); sp0 = uc.reg_read(UC_ARM_REG_SP)
    lr0 = uc.reg_read(UC_ARM_REG_LR); pc0 = uc.reg_read(UC_ARM_REG_PC)
    cpu._pending_irq = None; cpu._irq_due = False; cpu._due_irq = None; cpu._wfi_resume = None
    t0 = cpu.timer_enable; cpu.timer_enable = False
    uc.reg_write(UC_ARM_REG_CPSR, (cpsr0 & ~0x1F) | 0x13 | 0xC0)
    uc.reg_write(UC_ARM_REG_LR, SENT)
    uc.reg_write(UC_ARM_REG_SP, SCRATCH + SCRATCH_SZ - 0x10)
    uc.reg_write(UC_ARM_REG_R0, args[0]); uc.reg_write(UC_ARM_REG_R1, args[1])
    try: cpu.run(entry=entry, max_ins=cpu.ins + limit)
    except UcError as e: ok['err'] = str(e)
    finally:
        uc.hook_del(h)
        uc.reg_write(UC_ARM_REG_CPSR, cpsr0); uc.reg_write(UC_ARM_REG_SP, sp0)
        uc.reg_write(UC_ARM_REG_LR, lr0); uc.reg_write(UC_ARM_REG_PC, pc0)
        cpu.timer_enable = t0; cpu._stop_reason = ''
    return ok
img = open(IMG, 'rb').read()
cpu, _ = S.restore(img, S.read(SNAP), mode='strict', with_devices=True)
mu = cpu.mu; cpu.timer_enable = True
try: mu.mem_read(SCRATCH, 4)
except Exception: mu.mem_map(SCRATCH, SCRATCH_SZ)
mu.mem_write(SENT, (0xEAFFFFFE).to_bytes(4, 'little'))
cpu._stop_reason = ''; cpu.resume(cpu.ins + 200_000)
print('注入前后立即对比（中间不跑任何指令）')
for name, handle, mask, obj in TARGETS:
    slot = int(name)
    b = snap(mu, obj, slot)
    r = invoke(mu, cpu, EVENT_SET, [handle, mask], 200_000)
    a = snap(mu, obj, slot)
    print('')
    print('槽 %s  句柄 %d  掩码 0x%02X  event_set 到达哨兵=%s %s'
          % (name, handle, mask, r.get('sentinel'), r.get('err') or ''))
    print('   位图 +0x1C: 0x%08X -> 0x%08X' % (b['bitmap'] or 0, a['bitmap'] or 0))
    print('   对象 id   : %s -> %s' % (b['obj_id'], a['obj_id']))
    print('   等待链头  : 0x%08X/0x%08X -> 0x%08X/0x%08X'
          % (b['head0'] or 0, b['head4'] or 0, a['head0'] or 0, a['head4'] or 0))
    print('   TCB 状态  : %s -> %s   (掩码 0x%08X 模式 %s)'
          % (b['state'], a['state'], b['mask'] or 0, b['mode']))
    print('   TCB 链节点: 0x%08X/0x%08X -> 0x%08X/0x%08X'
          % (b['tcbnode0'] or 0, b['tcbnode4'] or 0, a['tcbnode0'] or 0, a['tcbnode4'] or 0))
