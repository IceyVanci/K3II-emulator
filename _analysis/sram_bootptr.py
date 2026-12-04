# -*- coding: utf-8 -*-
"""sram_bootptr.py - 验证 0x40006064..78 的初值来自启动 memcpy 表 (image 0x020DA31C + off)。"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG="_analysis/p0_image.bin"; BASE=0x02000000
data=open(IMG,"rb").read()
def u32(a):
    o=a-BASE; return int.from_bytes(data[o:o+4],"little")
SRC=0x020DA31C   # memcpy -> 0x40006000, 0x944 B
print("启动表: image 0x%08X (0x944 B) -> MMIO 0x40006000" % SRC)
print("\n=== 0x40006040..0x4000607C 的初值 (= image SRC+off) ===")
for off in range(0x40, 0x80, 4):
    a=SRC+off; v=u32(a)
    note=""
    if 0xC0000000<=v<=0xC0FFFFFF: note="On-Chip-SRAM 0xC0000000 区"
    if 0x00100000<=v<=0x00110000: note="RAM 0x0010xxxx"
    if 0x40000000<=v<=0x401FFFFF: note="MMIO 0x4000xxxx"
    print("  MMIO 0x%08X = image[0x%08X] = 0x%08X  %s" % (0x40006000+off, a, v, note))
print("\n=== 0xC0001F00..0xC0001F60 在镜像里有没有初始化源? 搜 0xC0001F20 字 ===")
t=0xC0001F20.to_bytes(4,"little"); i=0; hits=[]
while True:
    i=data.find(t,i)
    if i<0: break
    hits.append(BASE+i); i+=1
print("  字引用:", ["0x%08X"%h for h in hits])
t=0xC0001F40.to_bytes(4,"little"); i=0; hits2=[]
while True:
    i=data.find(t,i)
    if i<0: break
    hits2.append(BASE+i); i+=1
print("  0xC0001F40 字引用:", ["0x%08X"%h for h in hits2])
print("\n=== 0x020DA31C 表里 0x44/0x48/0x4C/0x50/0x58/0x5C 附近内容(前后各 0x40) ===")
for a in range(0x020DA370, 0x020DA3B0, 4):
    print("  0x%08X (off 0x%03X, ->0x%08X): 0x%08X" % (a, a-SRC, 0x40006000+(a-SRC), u32(a)))
