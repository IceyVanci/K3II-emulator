
# -*- coding: utf-8 -*-
"""m14_r09l —— 稳态里固件到底往调试 UART（0x30080000+0x54）写过没有。
若写过，我们就有「固件自己的 printf 输出」这条可观测通道。"""
import os, sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
for p in (ROOT,HERE):
    if p not in sys.path: sys.path.insert(0,p)
import profiles
from unicorn import UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_PC
PC = UC_ARM_REG_PC

BASE=0x30080000
cpu,_=profiles.build("P-resume")
hits=collections.Counter(); chars=[]
def hook(uc, access, address, size, value, user):
    hits[address-BASE]+=1
    if address-BASE in (0x54,):
        chars.append(value & 0x1FF)
h=cpu.mu.hook_add(UC_HOOK_MEM_WRITE, hook, None, BASE, BASE+0x10000)
t0=cpu.ins
target=cpu.ins+2_000_000
entry=cpu.mu.reg_read(PC)
cpu._stop_reason=""
try: cpu.run(entry=entry, max_ins=target)
except Exception as e: print("异常 %r"%(e,))
cpu.mu.hook_del(h)
print("窗口 %d 条指令内，对 0x30080000 块的写：%d 次" % (cpu.ins-t0, sum(hits.values())))
if hits:
    print("  偏移分布（前 8）：", [(("0x%02X"%k), v) for k,v in hits.most_common(8)])
    txt="".join(chr(c) for c in chars if 32 <= c < 127)
    print("  +0x54 写入的字符（可打印部分，前 200）：%r" % txt[:200])
else:
    print("  ⇒ 稳态里固件没有往这个调试口写过字节（所以控制台只有启动期那 6 个字符）")
