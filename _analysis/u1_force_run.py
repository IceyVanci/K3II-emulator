# -*- coding: utf-8 -*-
# U-1：强制派发探针 —— 绕过事件机制，直接“调用”每个任务类的主方法，看它做什么。
#   目的：认类。特别是看有没有哪个类会写 DPU（0x20800000-0x2082FFFF）。
import sys, os, json, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_MEM_WRITE, UC_HOOK_CODE, UcError
from unicorn.arm_const import (UC_ARM_REG_CPSR, UC_ARM_REG_SP, UC_ARM_REG_LR,
                               UC_ARM_REG_R0, UC_ARM_REG_PC)
from k3ii.engine import snapshot as S
img = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
rows = json.load(open(os.path.join(here, 'task_classes.json'), encoding='utf-8'))
cpu, _ = S.restore(img, S.read(os.path.join(root, '_checkpoints', 'boot.k3s')),
                   mode='strict', with_devices=True)
mu = cpu.mu
RANGES = {'DPU': (0x20800000, 0x20830000), 'GPIO': (0xD0002000, 0xD0003000),
          'USIO': (0x30080000, 0x30082000), 'EXIU': (0xFFF60000, 0xFFF70000)}
SENT = 0x40BFF000
STACK = 0x40380000
hits = collections.Counter()
def on_w(u, access, address, size, value, user):
    for name, (lo, hi) in RANGES.items():
        if lo <= address < hi: hits[name] += 1
mu.hook_add(UC_HOOK_MEM_WRITE, on_w)
mu.mem_write(SENT, (0xEAFFFFFE).to_bytes(4, 'little'))
print('%-5s %-11s %-5s %8s %-6s %s' % ('类', 'run(剥壳)', '槽', '执行条数', '停止', '外设写'))
results = []
for r in rows:
    obj = int(r['vtable'], 16)
    # 对象地址要从 TCB 取回：用第一个槽的 tcb+0x0C
    slot = r['slots'][0]
    tcb = 0x409F8008 + slot * 0xF0
    obj = int.from_bytes(bytes(mu.mem_read(tcb + 0x0C, 4)), 'little')
    run = int(r['run'], 16)
    hits.clear()
    cpsr0 = mu.reg_read(UC_ARM_REG_CPSR)
    sp0 = mu.reg_read(UC_ARM_REG_SP)
    lr0 = mu.reg_read(UC_ARM_REG_LR)
    rate0 = cpu.router.trace_write if hasattr(cpu.router, 'trace_write') else None
    mu.reg_write(UC_ARM_REG_CPSR, (cpsr0 & ~0x1F) | 0x13 | 0xC0)
    mu.reg_write(UC_ARM_REG_SP, STACK)
    mu.reg_write(UC_ARM_REG_LR, SENT)
    mu.reg_write(UC_ARM_REG_R0, obj)
    n0 = cpu.ins
    cpu.timer_enable = False
    reason = 'ok'
    try:
        mu.emu_start(run, SENT, count=200000)
    except UcError as e:
        reason = 'fault(%s)' % str(e).split('(')[-1][:12]
    except Exception as e:
        reason = 'err'
    used = cpu.ins - n0
    mu.reg_write(UC_ARM_REG_CPSR, cpsr0)
    mu.reg_write(UC_ARM_REG_SP, sp0 or 0x409F7FF8)
    mu.reg_write(UC_ARM_REG_LR, lr0)
    rng = {k: v for k, v in hits.items() if v}
    results.append((r['cls'], r['run'], slot, used, reason, rng))
    if used > 3 or rng:
        print('%-5s %-11s %-5d %8d %-6s %s' % (r['cls'], r['run'], slot, used, reason, rng or '-'))
print('')
tot = collections.Counter()
for cls, run, slot, used, reason, rng in results:
    for k, v in rng.items(): tot[k] += 1
print('有外设写的类数：%s' % dict(tot))
dpu = [x for x in results if x[5].get('DPU')]
print('写 DPU 的类：%s' % ([x[0] for x in dpu] or '无'))
