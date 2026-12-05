# -*- coding: utf-8 -*-
# M2-X1: PC distribution of the C-Core over 2M ins (where does it spend time?).
import sys, os, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_CPSR
from k3ii.engine.cpu import Cpu
from k3ii.engine.secondcore import SecondCore
img = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
cpu = Cpu(img, mode='strict', with_devices=True)
cpu.timer_enable = True; cpu._stop_reason = ''
cpu.run(entry=0x02000200, max_ins=1_000_000)
core = SecondCore(cpu); core.reset()
WIN = (0xC0000000, 0xC0010000)
core.uc.mem_write(WIN[0], bytes(cpu.mu.mem_read(WIN[0], WIN[1] - WIN[0])))
uc = core.uc
pc_cnt = collections.Counter()
region = collections.Counter()
modes = collections.Counter()
n = {'v': 0}
def on_c(u, address, size, user):
    n['v'] += 1
    pc_cnt[address] += 1
    region[(address >> 20) << 20] += 1
    modes[u.reg_read(UC_ARM_REG_CPSR) & 0x1F] += 1
uc.hook_add(UC_HOOK_CODE, on_c, begin=0x00000000, end=0xFFFFFFFF)
total = 0
for chunk in range(1, 21):
    r = core.run(max_ins=100_000, timeout_s=8.0)
    total += 100_000
    if r['reason'] != 'count':
        print('stopped reason=%s pc=0x%08X' % (r['reason'], r['pc'])); break
print('ran %d ins; hook fired %d times' % (total, n['v']))
print('')
print('按 1MB 区域分布（前 10）：')
for base, c in region.most_common(10):
    print('   0x%08X-0x%08X  %d 次 (%.1f%%)' % (base, base + 0x100000, c, 100.0 * c / max(1, n['v'])))
print('')
print('运行模式分布：%s' % dict(modes))
print('')
print('最热的 12 个 PC：')
for a, c in pc_cnt.most_common(12):
    print('   0x%08X  %d 次 (%.2f%%)' % (a, c, 100.0 * c / max(1, n['v'])))
