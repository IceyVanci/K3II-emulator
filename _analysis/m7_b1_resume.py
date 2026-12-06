# -*- coding: utf-8 -*-
# M7-B1：从检查点续跑，present 区域 / 按键区域是否被执行
import sys, os, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_CODE, UcError
from unicorn.arm_const import *
import profiles
cpu, prof = profiles.build('P-resume')
mu = cpu.mu
hits = collections.Counter()
def mk(k):
    def f(uc, a, sz, user): hits[k] += 1
    return f
for a, name in ((0x02752074, 'present-main'), (0x02752FA4, 'present-shell'),
                (0x02795764, 'commit'), (0x0209C02C, 'key-poll'), (0x0209C720, 'key-collapse'),
                (0x0209BFE8, 'key-sample')):
    mu.hook_add(UC_HOOK_CODE, mk(name), None, a, a)
mu.hook_add(UC_HOOK_CODE, mk('region 0x0275xxxx'), None, 0x02750000, 0x02760000)
mu.hook_add(UC_HOOK_CODE, mk('region 0x0209Cxxx'), None, 0x0209C000, 0x0209D000)
cpu.timer_enable = True
cpu._stop_reason = ''
tgt = cpu.ins + 3_000_000
entry = mu.reg_read(UC_ARM_REG_PC)
try:
    cpu.run(entry=entry, max_ins=tgt)
except UcError as e:
    print('UcError', e)
print('ins=%d stop=%s' % (cpu.ins, cpu._stop_reason))
for k, v in hits.most_common():
    print('  %-18s %d' % (k, v))
if not hits:
    print('  所有目标区域在该窗口内 0 次执行')
