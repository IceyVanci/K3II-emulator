# -*- coding: utf-8 -*-
import sys, os, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
BASE = 0x02000000
def stats(lo, hi, label):
    push = 0; bl = 0; total = 0; zero = 0
    for a in range(lo, hi, 4):
        o = a - BASE
        if o + 4 > len(data): break
        w = int.from_bytes(data[o:o+4], 'little')
        total += 1
        if w == 0: zero += 1
        if (w & 0xFFFF0000) == 0xE92D0000: push += 1
        if (w & 0x0F000000) == 0x0B000000: bl += 1
    print('%-22s 共 %6d 字  push=%5d(%4.1f%%)  bl=%5d(%4.1f%%)  零=%5d(%4.1f%%)'
          % (label, total, push, 100.0*push/total, bl, 100.0*bl/total, zero, 100.0*zero/total))
stats(0x02A58000, 0x02A80000, '0x02A58000-0x02A80000')
stats(0x02550000, 0x02570000, '0x02550000-0x02570000')
stats(0x024F0000, 0x02510000, '0x024F0000-0x02510000(DPU驱动区)')
stats(0x026D0000, 0x026F0000, '0x026D0000-0x026F0000(任务体区)')
print('')
print('0x02A58FD0 附近 16 字节: ' + data[0x02A58FD0-BASE:0x02A58FD0-BASE+16].hex())
print('0x02A58FD0 处前后 4 个字:', ['0x%08X' % int.from_bytes(data[0x02A58FD0-BASE+i:0x02A58FD0-BASE+i+4],'little') for i in (0,4,8,12)])
print('')
print('== 0x02A58FD0 作为字面量在镜像里出现几处？==')
import struct
pat = struct.pack('<I', 0x02A58FD0)
cnt = data.count(pat)
print('   %d 处' % cnt)
