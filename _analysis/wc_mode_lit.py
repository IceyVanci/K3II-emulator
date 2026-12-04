# -*- coding: utf-8 -*-
# 确认 0x02753C3C 读的到底是哪个寄存器
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
BASE = 0x02000000
def rd(a): return int.from_bytes(data[a-BASE:a-BASE+4], 'little')
# 0x02753C3C ldr r0,[pc,#0x38] -> 0x02753C44+0x38 = 0x02753C7C
# 0x02753C4C ldr r1,[pc,#0x2c] -> 0x02753C54+0x2c = 0x02753C80
print('池 0x02753C7C = 0x%08X  (缓存标志的地址)' % rd(0x02753C7C))
print('池 0x02753C80 = 0x%08X  (硬件寄存器基址)' % rd(0x02753C80))
# 0x02753C6C ldr r0,[pc,#0x10] -> 0x02753C74+0x10 = 0x02753C84
print('池 0x02753C84 = 0x%08X  (相邻函数的另一个寄存器)' % rd(0x02753C84))
