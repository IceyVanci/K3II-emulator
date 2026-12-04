# -*- coding: utf-8 -*-
# T-20：谁把 0x40008120 写进内存（栈/异常帧）？谁在“空”的 0x40008xxx 上读？
import sys, os, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_MEM_WRITE, UC_HOOK_MEM_READ
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_LR, UC_ARM_REG_SP
from k3ii.engine.cpu import Cpu
from k3ii.engine.secondcore import SecondCore
img = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
WIN = (0xC0000000, 0xC0010000); DRAM = (0x40000000, 0x40C00000)
cpu = Cpu(img, mode='strict', with_devices=True); cpu.timer_enable = True
cpu._stop_reason = ''; cpu.run(entry=0x02000200, max_ins=1_000_000)
core = SecondCore(cpu); core.reset()
core.uc.mem_write(WIN[0], bytes(cpu.mu.mem_read(WIN[0], WIN[1]-WIN[0])))
core.uc.mem_write(DRAM[0], bytes(cpu.mu.mem_read(DRAM[0], DRAM[1]-DRAM[0])))
hits = []
def on_w(u, access, address, size, value, user):
    if (value & 0xFFFFFFFF) in (0x40008120, 0x4000811C, 0x40008124):
        if len(hits) < 40:
            hits.append(('写', address, value & 0xFFFFFFFF, u.reg_read(UC_ARM_REG_PC), u.reg_read(UC_ARM_REG_LR), u.reg_read(UC_ARM_REG_SP)))
reads = collections.Counter(); rpc = {}
def on_r(u, access, address, size, value, user):
    reads[address] += 1
    rpc.setdefault(address, u.reg_read(UC_ARM_REG_PC))
core.uc.hook_add(UC_HOOK_MEM_WRITE, on_w)
core.uc.hook_add(UC_HOOK_MEM_READ, on_r, begin=0x40008000, end=0x40008FFF)
for step in range(1, 200):
    r = core.run(max_ins=10000, timeout_s=10.0)
    if r['reason'] != 'count': break
print('第二核跑到约 %d 条，停止=%s pc=0x%08X' % (step*10000, r['reason'], r['pc']))
print('')
print('== 写入 0x4000812x 这个值的时刻 ==')
if not hits: print('   （一次都没有）')
for kind, a, v, pc, lr, sp in hits[:20]:
    print('   %s [0x%08X]=0x%08X  pc=0x%08X lr=0x%08X sp=0x%08X' % (kind, a, v, pc, lr, sp))
print('')
print('== 读 0x40008000-0x40008FFF ==')
print('   共 %d 次，%d 个地址' % (sum(reads.values()), len(reads)))
for a, n in reads.most_common(10):
    print('   0x%08X  %d 次  pc=0x%08X' % (a, n, rpc[a]))
