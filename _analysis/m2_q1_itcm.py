# -*- coding: utf-8 -*-
# M2-Q1：从 C-Core 运行期内存里把 ITCM 0x00003630-0x000037D0 dump 出来并反汇编。
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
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
core.run(max_ins=60_000, timeout_s=8.0)
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def dump(lo, hi, label):
    print('== %s 0x%08X-0x%08X ==' % (label, lo, hi))
    try:
        blob = bytes(uc.mem_read(lo, hi - lo))
    except Exception as e:
        print('   读不到: %s' % e)
        return
    for ins in md.disasm(blob, lo):
        print('   0x%08X  %-8s %s' % (ins.address, ins.mnemonic, ins.op_str))
    print('')
dump(0x00003630, 0x00003680, 'IRQ 目标 0x3640 附近')
dump(0x00003750, 0x000037D0, 'SVC 目标 0x377C 附近')
