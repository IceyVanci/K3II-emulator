# -*- coding: utf-8 -*-
# M7-B2：0x0275xxxx 里到底哪些函数在跑（记录 PC）
import sys, os, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_CODE, UcError
from unicorn.arm_const import *
import profiles
cpu, prof = profiles.build('P-resume')
mu = cpu.mu
pcs = collections.Counter()
def f(uc, a, sz, user): pcs[a] += 1
mu.hook_add(UC_HOOK_CODE, f, None, 0x02750000, 0x02760000)
cpu.timer_enable = True; cpu._stop_reason = ''
tgt = cpu.ins + 1_500_000
try: cpu.run(entry=mu.reg_read(UC_ARM_REG_PC), max_ins=tgt)
except UcError as e: print('UcError', e)
print('ins=%d  不同 PC=%d' % (cpu.ins, len(pcs)))
for a, n in pcs.most_common(20):
    print('  %08X  n=%d' % (a, n))
