
# -*- coding: utf-8 -*-
"""m14_r07e —— 在**现场**hook 切换函数的各个门禁站点，比较折叠前后哪一步不再被走到。"""
import os, sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
for p in (ROOT,HERE):
    if p not in sys.path: sys.path.insert(0,p)
import profiles
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R4, UC_ARM_REG_PC
from k3ii.host.keypad import KeyPad

SITES={
    0x0213EE24:"函数入口（r0=任务对象）",
    0x0213EE4C:"门禁A 结果（0x212BCE0）",
    0x0213EE58:"门禁B 结果（0x212BC90）",
    0x0213EE64:"门禁C tst r4,#0xC0",
    0x0213EE7C:"好路径：ldr r0,[r4,#0x80]",
    0x0213EE98:"切换块",
}
def measure(cpu, n):
    hits=collections.Counter(); vals=collections.Counter()
    def hook(uc, address, size, user):
        hits[address]+=1
        if address==0x0213EE7C:
            r4=uc.reg_read(UC_ARM_REG_R4)
            try: vals[int.from_bytes(bytes(uc.mem_read(r4+0x80,4)),"little")]+=1
            except Exception: pass
        elif address in (0x0213EE4C,0x0213EE58):
            vals[("gate",hex(address),uc.reg_read(UC_ARM_REG_R0)&0xFFFFFFFF)]+=1
    hs=[cpu.mu.hook_add(UC_HOOK_CODE, hook, None, a, a) for a in SITES]
    target=cpu.ins+n; entry=cpu.mu.reg_read(UC_ARM_REG_PC); cpu._stop_reason=""
    try: cpu.run(entry=entry, max_ins=target)
    except Exception as e: print("  运行异常 %r"%(e,))
    for h in hs: cpu.mu.hook_del(h)
    return hits, vals

for label, collapse in (("折叠前", False), ("折叠后", True)):
    cpu,_=profiles.build("P-resume")
    if collapse:
        kp=KeyPad(cpu); kp.press("KEY91"); kp.collapse(2)
    hits,vals=measure(cpu, 3_000_000)
    print("%s（3,000,000 条）：" % label)
    for a,desc in SITES.items():
        print("   0x%08X %-26s 命中 %d" % (a, desc, hits[a]))
    if vals:
        print("   现场值样本：", dict(list(vals.items())[:6]))
    print()
