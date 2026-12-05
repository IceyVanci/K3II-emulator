# -*- coding: utf-8 -*-
# M2-Q2：SVC 号 <6 走 0x38F8 —— 看它怎么处理，以及为什么会反复 svc #3。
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
def u32(a):
    try: return int.from_bytes(bytes(uc.mem_read(a, 4)), 'little')
    except Exception: return None
def dump(lo, hi, label):
    print('== %s 0x%08X-0x%08X ==' % (label, lo, hi))
    blob = bytes(uc.mem_read(lo, hi - lo))
    for ins in md.disasm(blob, lo):
        print('   0x%08X  %-8s %s' % (ins.address, ins.mnemonic, ins.op_str))
    print('')
dump(0x000038F0, 0x00003960, 'SVC<6 的处理 0x38F8')
print('SVC 6..0x10 的跳转表 [0x37AC..0x37D4]：')
for k in range(11):
    a = 0x37AC + k * 4
    print('   [0x%08X] = 0x%08X' % (a, u32(a) or 0))
