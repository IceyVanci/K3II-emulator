# -*- coding: utf-8 -*-
"""P0：用固件自己的 event_set 唤醒被阻塞任务 —— 判断“没人喊”还是“喊了听不见”。

设计（见 docs/PENTAX-K3II-下一阶段方案-v6.0-2026-12-05.md §4）：
  1. 从 _checkpoints/boot.k3s 恢复（此时所有任务已阻塞、系统在 idle-wfi 空转）
  2. 先跑 --stable 条让系统稳定下来（E-8c 的教训：有待处理中断时直接改 PC 会被抢占）
  3. 用与 k3ii/host/keypad.py 相同的 _invoke 方式，在客户机里执行固件自己的
     event_set(handle, mask) = 0x0212A6E0
  4. 恢复现场，再跑 --observe 条，看目标槽是否被真正派发

判据：目标任务类的 run 入口被取指（= 被派发），或它的 TCB+0xE0（保存的 SP）发生变化。

用法：
    & $PY _analysis/p0_wake.py --target control
    & $PY _analysis/p0_wake.py --target 67
"""
import argparse
import collections
import gc
import json
import os
import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here)
sys.path.insert(0, root)

from unicorn import (UC_HOOK_CODE, UC_HOOK_MEM_WRITE, UcError)
from unicorn.arm_const import (UC_ARM_REG_CPSR, UC_ARM_REG_SP, UC_ARM_REG_LR,
                               UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_PC)

from k3ii.engine import snapshot as S

IMG = os.path.join(here, 'p0_image.bin')
SNAP = os.path.join(root, '_checkpoints', 'boot.k3s')
EVENT_SET = 0x0212A6E0
TB, ST = 0x409F8008, 0xF0          # TCB 表基址与步长（实测）
SENT = 0x40BFF000                  # 返回哨兵（DRAM 内，写死循环）
SCRATCH, SCRATCH_SZ = 0x0F000000, 0x10000
DPU_LO, DPU_HI = 0x20800000, 0x20830000

# 槽 -> (句柄, 掩码)，本方案 §1 已核对：公式算出的句柄与对象 +0x08 存的值逐一相符
TARGETS = {
    '65': (105, 0x04),
    '66': (106, 0x01),
    '67': (107, 0x01),
    '69': (55,  0x01),
    '73': (121, 0x0C),
}


def load_class_runs():
    p = os.path.join(here, 'task_classes.json')
    rows = json.load(open(p, encoding='utf-8'))
    by_slot = {}
    for r in rows:
        for s in r['slots']:
            by_slot[s] = (r['run_raw'], r['run'])
    return by_slot


def u32(mu, a):
    try:
        return int.from_bytes(bytes(mu.mem_read(a, 4)), 'little')
    except Exception:
        return None


def u8(mu, a):
    try:
        return bytes(mu.mem_read(a, 1))[0]
    except Exception:
        return -1


def tcb_dist(mu):
    c = collections.Counter()
    for s in range(96):
        st = u8(mu, TB + s * ST + 0x3B)
        if st < 0:
            break
        c[st] += 1
    return dict(sorted(c.items()))


def invoke(uc, cpu, entry, args, limit):
    '在客户机里执行一段固件代码，LR 指向哨兵；返回是否正常到达哨兵。'
    reached = {'ok': False}

    def hook(u, address, size, user):
        if address == SENT:
            reached['ok'] = True
            u.emu_stop()

    h = uc.hook_add(UC_HOOK_CODE, hook)
    cpsr0 = uc.reg_read(UC_ARM_REG_CPSR)
    sp0 = uc.reg_read(UC_ARM_REG_SP)
    lr0 = uc.reg_read(UC_ARM_REG_LR)
    pc0 = uc.reg_read(UC_ARM_REG_PC)
    cpu._pending_irq = None
    cpu._irq_due = False
    cpu._due_irq = None
    cpu._wfi_resume = None
    timer0 = cpu.timer_enable
    cpu.timer_enable = False
    uc.reg_write(UC_ARM_REG_CPSR, (cpsr0 & ~0x1F) | 0x13 | 0xC0)
    uc.reg_write(UC_ARM_REG_LR, SENT)
    uc.reg_write(UC_ARM_REG_SP, SCRATCH + SCRATCH_SZ - 0x10)
    for i, a in enumerate(args[:2]):
        uc.reg_write([UC_ARM_REG_R0, UC_ARM_REG_R1][i], a)
    try:
        cpu.run(entry=entry, max_ins=cpu.ins + limit)
    except UcError as e:
        reached['error'] = str(e)
    except Exception as e:
        reached['error'] = repr(e)
    finally:
        uc.hook_del(h)
        uc.reg_write(UC_ARM_REG_CPSR, cpsr0)
        uc.reg_write(UC_ARM_REG_SP, sp0)
        uc.reg_write(UC_ARM_REG_LR, lr0)
        uc.reg_write(UC_ARM_REG_PC, pc0)
        cpu.timer_enable = timer0
        cpu._stop_reason = ''
    return reached


def main(argv=None):
    ap = argparse.ArgumentParser(description='P0 唤醒验证')
    ap.add_argument('--target', default='control',
                    help='control / 65 / 66 / 67 / 69 / 73 / all')
    ap.add_argument('--stable', type=int, default=200_000)
    ap.add_argument('--observe', type=int, default=2_000_000)
    ap.add_argument('--invoke-limit', type=int, default=200_000)
    ap.add_argument('--trace', action='store_true', help='记录 DPU 写的 (pc,addr,value) 与最后若干 PC')
    args = ap.parse_args(argv)

    img = open(IMG, 'rb').read()
    cpu, _ = S.restore(img, S.read(SNAP), mode='strict', with_devices=True)
    mu = cpu.mu
    cpu.timer_enable = True

    # 注入用的临时栈：不在 A9 的映射里就补上（与 KeyPad 同法）
    try:
        mu.mem_read(SCRATCH, 4)
    except Exception:
        mu.mem_map(SCRATCH, SCRATCH_SZ)
    mu.mem_write(SENT, (0xEAFFFFFE).to_bytes(4, 'little'))

    # 稳定
    # 注意：cpu.run(entry, max_ins) 里的 max_ins 是**绝对指令数**，不是预算。
    # 第一版直接传 args.stable 导致了「1.142e9 >= 2e5 立刻停」，两个阶段都没跑。
    cpu._stop_reason = ''
    cpu.resume(cpu.ins + args.stable)

    targets = (list(TARGETS) if args.target == 'all'
               else ([] if args.target == 'control' else [args.target]))
    runs = load_class_runs()

    # 记录目标任务类的 run 入口被取指的次数
    hits = collections.Counter()
    watch = {}
    for t in targets:
        rr = runs.get(int(t))
        if rr:
            for a in rr:
                watch[int(a, 16)] = t
    if watch:
        def on_code(u, address, size, user):
            t = watch.get(address)
            if t is not None:
                hits[t] += 1
        mu.hook_add(UC_HOOK_CODE, on_code, begin=min(watch), end=max(watch))

    # 显示 API / 驱动的进入次数（P1 新查出的地址）
    API = {0x024F4D14: 'upload', 0x024F4050: 'present', 0x024F41A8: 'dpu41A8',
           0x024B73C0: 'api_upload', 0x024B72C4: 'api_present', 0x024F34A4: 'dpu34A4'}
    api_hits = collections.Counter()

    def on_api(u, address, size, user):
        api_hits[API[address]] += 1

    for a in API:
        mu.hook_add(UC_HOOK_CODE, on_api, begin=a, end=a)

    dpu = {'n': 0}
    devs = [(d.base, d.base + d.size) for d in cpu.router.devices]
    devw = {'n': 0}

    trace = []

    def on_w(u, access, address, size, value, user):
        if DPU_LO <= address < DPU_HI:
            dpu['n'] += 1
            if args.trace and len(trace) < 40:
                trace.append((u.reg_read(UC_ARM_REG_PC), address, value & 0xFFFFFFFF))
        for lo, hi in devs:
            if lo <= address < hi:
                devw['n'] += 1
                break

    mu.hook_add(UC_HOOK_MEM_WRITE, on_w)

    before = {}
    for t in targets:
        b = TB + int(t) * ST
        before[t] = (u8(mu, b + 0x3B), u32(mu, b + 0xE0), u32(mu, b + 0x40), u32(mu, b + 0x70))

    injected = []
    for t in targets:
        handle, mask = TARGETS[t]
        r = invoke(mu, cpu, EVENT_SET, [handle, mask], args.invoke_limit)
        injected.append({'slot': t, 'handle': handle, 'mask': mask,
                         'reached_sentinel': r.get('ok'), 'error': r.get('error')})

    cpu.timer_enable = True
    cpu._stop_reason = ''
    res = cpu.resume(cpu.ins + args.observe)

    uart = ''
    for d in cpu.router.devices:
        if hasattr(d, 'get_text'):
            uart = d.get_text()
            break

    out = {
        'target': args.target,
        'injected': injected,
        'observe_ins': res.get('instructions'),
        'stop_reason': res.get('stop_reason'),
        'run_hits': dict(hits),
        'api_hits': dict(api_hits),
        'dpu_writes': dpu['n'],
        'device_writes': devw['n'],
        'console': uart[:40],
        'tcb_dist': tcb_dist(mu),
        'before': {k: [v[0], v[1], v[2], v[3]] for k, v in before.items()},
        'after': {t: [u8(mu, TB + int(t) * ST + 0x3B),
                      u32(mu, TB + int(t) * ST + 0xE0),
                      u32(mu, TB + int(t) * ST + 0x40),
                      u32(mu, TB + int(t) * ST + 0x70)] for t in targets},
    }
    for d in cpu.router.devices:
        if hasattr(d, 'frames') and hasattr(d, 'capture'):
            out['dpu_stats'] = {'frames': len(d.frames), 'capture': len(d.capture),
                                'other_writes': getattr(d, 'other_writes', None),
                                'expand_writes': getattr(d, 'expand_writes', None)}
            break

    if args.trace:
        out['dpu_trace'] = [['0x%08X' % p, '0x%08X' % a, '0x%08X' % v] for p, a, v in trace]
        out['final_pc'] = '0x%08X' % mu.reg_read(UC_ARM_REG_PC)
    print(json.dumps(out, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
