# -*- coding: utf-8 -*-
# M2-Q3：SVC<6 最终跳到 0x0100F800 —— 看它是谁、为什么会导致 svc#3 重入。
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
print('== 0x0100F7E0-0x0100F840（运行期内存）==')
try:
    blob = bytes(uc.mem_read(0x0100F7E0, 0x60))
    for ins in md.disasm(blob, 0x0100F7E0):
        print('   0x%08X  %-8s %s' % (ins.address, ins.mnemonic, ins.op_str))
except Exception as e:
    print('   读不到: %s' % e)
print('')
print('== 镜像里 0x0100F800 附近（作对照，镜像不含该段则为空）==')
BASE = 0x02000000
data = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
print('   镜像长度 0x%X；0x0100F800 在镜像内吗: %s' % (len(data), 0x0100F800 - BASE < len(data)))
