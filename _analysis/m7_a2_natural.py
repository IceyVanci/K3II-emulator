# -*- coding: utf-8 -*-
# M7-A2：自然启动里按键链路是否被执行（采样/折叠/矩阵服务）
import sys, os, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_CODE, UcError
from unicorn.arm_const import *
import profiles
TARGETS = {0x010026D8: 'sampler(C-Core 段)', 0x020DAF38: 'sampler(镜像副本)',
           0x0209BFE8: 'matrix_one', 0x0209C02C: 'matrix_all', 0x0209C720: 'collapse',
           0x0209BE68: 'prepare'};
cpu, prof = profiles.build('P-cold')
mu = cpu.mu
hits = collections.Counter()
for t in TARGETS:
    def mk(tt):
        def f(uc, a, sz, user): hits[tt] += 1
        return f
    mu.hook_add(UC_HOOK_CODE, mk(t), None, t, t)
st = cpu.run(entry=0x02000200, max_ins=4_000_000)
print('ins=%d stop=%s' % (cpu.ins, st.get('stop_reason')))
for t, name in TARGETS.items():
    print('  %-22s %08X  命中 %d' % (name, t, hits[t]))
