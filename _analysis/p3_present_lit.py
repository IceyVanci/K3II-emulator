# -*- coding: utf-8 -*-
# P3：0x024F4050（present）里那两个全局指针是什么？—— busy 位与状态字
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
BASE = 0x02000000
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def rd(a): return int.from_bytes(data[a-BASE:a-BASE+4], 'little')
# 0x024F4064 ldr r0,[pc,#0xa2c]  -> 地址 0x024F406C + 0xa2c
# 0x024F4074 ldr r6,[pc,#-0x4cc] -> 地址 0x024F407C - 0x4cc  （U=0，负偏移）
# 0x024F4090 ldr r0,[pc,#-0x4b8] -> 地址 0x024F4098 - 0x4b8
# 0x024F4100 ldr r0,[pc,#-0x500] -> 地址 0x024F4108 - 0x500
# 0x024F411C ldr r1,[pc,#-0x518] -> 地址 0x024F4124 - 0x518
# 0x024F4148 ldr r6,[pc,#-0x5a0] -> 地址 0x024F4150 - 0x5a0
for lit, note in ((0x024F406C + 0xa2c, 'busy/状态 全局'),
                 (0x024F407C - 0x4cc, 'dpu ctx 全局'),
                 (0x024F4098 - 0x4b8, '触发寄存器'),
                 (0x024F4108 - 0x500, '缓冲指针表'),
                 (0x024F4124 - 0x518, '另一个表'),
                 (0x024F4150 - 0x5a0, '0x024F4144 用的 ctx')):
    print('池 0x%08X = 0x%08X   %s' % (lit, rd(lit), note))
print('')
print('== 0x024F4A90 附近 16 个字（看这张池表）==')
for i in range(0, 0x40, 4):
    a = 0x024F4A90 + i
    print('   0x%08X = 0x%08X' % (a, rd(a)))
