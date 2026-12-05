# -*- coding: utf-8 -*-
# M2-AB1: disassemble 0x0100F3A0-0x0100F3C0 from the C-Core runtime memory.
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
core.run(max_ins=400_000, timeout_s=20.0)
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def dump(lo, hi, label):
    print('== %s 0x%08X-0x%08X ==' % (label, lo, hi))
    try:
        blob = bytes(uc.mem_read(lo, hi - lo))
    except Exception as e:
        print('   read failed: %s' % e); return
    for ins in md.disasm(blob, lo):
        mark = '   <<< executed before jump' if ins.address == 0x0100F3A8 else ''
        print('   0x%08X  %-8s %s%s' % (ins.address, ins.mnemonic, ins.op_str, mark))
    print('')
dump(0x0100F390, 0x0100F3C0, 'around 0x0100F3A8')
