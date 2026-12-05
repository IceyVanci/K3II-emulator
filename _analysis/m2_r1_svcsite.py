# -*- coding: utf-8 -*-
# M2-R1：vector 模式下，每次进 SVC 向量前的那条 svc 指令在哪里？
import sys, os, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_CPSR, UC_ARM_REG_PC
from k3ii.engine.cpu import Cpu
from k3ii.engine.secondcore import SecondCore
img = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
cpu = Cpu(img, mode='strict', with_devices=True)
cpu.timer_enable = True; cpu._stop_reason = ''
cpu.run(entry=0x02000200, max_ins=1_000_000)
core = SecondCore(cpu, svc_entry='vector'); core.reset()
WIN = (0xC0000000, 0xC0010000)
core.uc.mem_write(WIN[0], bytes(cpu.mu.mem_read(WIN[0], WIN[1] - WIN[0])))
uc = core.uc
cnt = collections.Counter()
first = {}
N = [0]
def on_vec(u, address, size, user):
    lr = u.reg_read(UC_ARM_REG_LR) & 0xFFFFFFFF
    site = (lr - 4) & 0xFFFFFFFF
    cnt[site] += 1
    N[0] += 1
    if site not in first:
        first[site] = (N[0], u.reg_read(UC_ARM_REG_CPSR) & 0xFFFFFFFF)
uc.hook_add(UC_HOOK_CODE, on_vec, begin=0x00000008, end=0x00000008)
total = 0
for chunk in range(1, 60):
    r = core.run(max_ins=20_000, timeout_s=8.0)
    total += 20_000
    if r['reason'] != 'count':
        print('停止: reason=%s pc=0x%08X' % (r['reason'], r['pc'])); break
    if 0x40000000 <= r['pc'] < 0x40C00000:
        print('进入 DRAM pc=0x%08X' % r['pc']); break
    if total >= 400_000: break
print('跑到 %d 条，进向量 %d 次' % (total, N[0]))
print('')
print('按 svc 指令地址统计（前 12）：')
for site, n in cnt.most_common(12):
    f = first[site]
    print('   svc 在 0x%08X  %d 次  首次第 %d 次调用 cpsr=0x%08X(mode 0x%02X)'
          % (site, n, f[0], f[1], f[1] & 0x1F))
