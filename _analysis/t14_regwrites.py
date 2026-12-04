# -*- coding: utf-8 -*-
# T-14：第二核对外部寄存器的所有写（去掉 DRAM / 自己的 SRAM），找 DMA 描述符模式。
import sys, os, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_PC
from k3ii.engine.cpu import Cpu
from k3ii.engine.secondcore import SecondCore
img = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
WIN = (0xC0000000, 0xC0010000); DRAM = (0x40000000, 0x40C00000)
cpu = Cpu(img, mode='strict', with_devices=True); cpu.timer_enable = True
cpu._stop_reason = ''; cpu.run(entry=0x02000200, max_ins=1_000_000)
core = SecondCore(cpu); core.reset()
core.uc.mem_write(WIN[0], bytes(cpu.mu.mem_read(WIN[0], WIN[1]-WIN[0])))
core.uc.mem_write(DRAM[0], bytes(cpu.mu.mem_read(DRAM[0], DRAM[1]-DRAM[0])))
rec = []
def on_w(u, access, address, size, value, user):
    if DRAM[0] <= address < DRAM[1]: return
    if 0x00000000 <= address < 0x00110000: return     # 第二核自己的 SRAM（含 0 地址向量表）
    if 0x02000000 <= address < 0x03010000: return
    if len(rec) < 400: rec.append((address, value & 0xFFFFFFFF, u.reg_read(UC_ARM_REG_PC)))
core.uc.hook_add(UC_HOOK_MEM_WRITE, on_w)
reason = 'count'
for step in range(1, 200):
    r = core.run(max_ins=10000, timeout_s=10.0)
    if r['reason'] != 'count':
        reason = r['reason']; break
print('第二核跑了约 %d 条，停止=%s pc=0x%08X' % (step*10000, reason, core.pc))
print('对外部寄存器的写共 %d 次（前 400 条已记录）' % len(rec))
byaddr = collections.Counter(a for a, v, p in rec)
print('')
print('按地址（前 25）:')
for a, n in byaddr.most_common(25):
    vals = [v for aa, v, p in rec if aa == a][:3]
    pcs = sorted({p for aa, v, p in rec if aa == a})[:2]
    print('   0x%08X  %4d 次  值样例=%s  pc=%s' % (a, n, ['0x%08X' % v for v in vals], ['0x%08X' % p for p in pcs]))
print('')
print('前 30 条原始记录:')
for a, v, p in rec[:30]:
    print('   [0x%08X] = 0x%08X   pc=0x%08X' % (a, v, p))
