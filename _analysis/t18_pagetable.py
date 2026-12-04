# -*- coding: utf-8 -*-
# T-18：第二核往 0x40000000 每页写 1024 个字 —— 这**正好是一张 ARM 一级页表**的形态。
#       读回来逐条解析，看它是不是页表、覆盖哪些虚拟地址、是不是恒等映射。
import sys, os, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from k3ii.engine.cpu import Cpu
from k3ii.engine.secondcore import SecondCore
img = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
WIN = (0xC0000000, 0xC0010000); DRAM = (0x40000000, 0x40C00000)
cpu = Cpu(img, mode='strict', with_devices=True); cpu.timer_enable = True
cpu._stop_reason = ''; cpu.run(entry=0x02000200, max_ins=1_000_000)
core = SecondCore(cpu); core.reset()
core.uc.mem_write(WIN[0], bytes(cpu.mu.mem_read(WIN[0], WIN[1]-WIN[0])))
core.uc.mem_write(DRAM[0], bytes(cpu.mu.mem_read(DRAM[0], DRAM[1]-DRAM[0])))
for step in range(1, 200):
    r = core.run(max_ins=10000, timeout_s=10.0)
    if r['reason'] != 'count': break
print('第二核跑到约 %d 条停止=%s' % (step*10000, r['reason']))
raw = bytes(core.uc.mem_read(0x40000000, 0x4000))
ents = [int.from_bytes(raw[i:i+4], 'little') for i in range(0, len(raw), 4)]
kinds = collections.Counter(e & 3 for e in ents)
print('')
print('0x40000000 起的 4096 个字里，低两位分布: %s' % dict(kinds))
print('   00=无效 01=粗页表 10=段(1MB) 11=细页表')
sec = [(i, e) for i, e in enumerate(ents) if (e & 3) == 2]
print('段描述符 %d 个' % len(sec))
ident = sum(1 for i, e in sec if (e & 0xFFF00000) == ((i << 20) & 0xFFF00000))
print('其中恒等映射 %d 个（%.0f%%）' % (ident, 100.0*ident/max(1, len(sec))))
print('')
print('前 12 个段:')
for i, e in sec[:12]:
    print('   虚拟 0x%08X -> 物理 0x%08X  标志=0x%05X' % (i << 20, e & 0xFFF00000, e & 0xFFFFF))
print('')
nz = [(i, e) for i, e in sec if (e & 0xFFF00000) != ((i << 20) & 0xFFF00000)]
print('非恒等映射的段（最多列 12 个）:')
for i, e in nz[:12]:
    print('   虚拟 0x%08X -> 物理 0x%08X  标志=0x%05X' % (i << 20, e & 0xFFF00000, e & 0xFFFFF))
if not nz: print('   （全部恒等映射）')
print('')
print('虚拟 0x40000000 对应的项（下标 0x400）:', '0x%08X' % ents[0x400])
