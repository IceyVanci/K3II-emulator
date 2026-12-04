# -*- coding: utf-8 -*-
"""sram_swtab.py - 转储开关号表 0x020BE3F0 与 0x00103068 表(镜像 0x020D9A44)，验证布局。"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG="_analysis/p0_image.bin"; BASE=0x02000000
data=open(IMG,"rb").read()
def u32(a):
    o=a-BASE; return int.from_bytes(data[o:o+4],"little")
def u16(a):
    o=a-BASE; return int.from_bytes(data[o:o+2],"little")

print("=== 0x020BE3F0 起 0x190 字节, 按 8 字节/项 ===")
for i in range(50):
    a=0x020BE3F0+i*8
    w0,w1=u32(a),u32(a+4)
    print("  [%2d] id=0x%02X  0x%08X 0x%08X   (u16: %04X %04X %04X %04X)  (u8: %02X %02X %02X %02X %02X %02X %02X %02X)"
          % (i,i,w0,w1, u16(a),u16(a+2),u16(a+4),u16(a+6),
             data[a-BASE],data[a+1-BASE],data[a+2-BASE],data[a+3-BASE],
             data[a+4-BASE],data[a+5-BASE],data[a+6-BASE],data[a+7-BASE]))
print("\n=== 表后面 0x020BE580..0x020BE5A0 (确认表长) ===")
for a in range(0x020BE560,0x020BE5A0,16):
    print("  0x%08X: %s" % (a, " ".join("%08X"%u32(a+4*k) for k in range(4))))
print("\n=== 谁引用 0x020BE3F0 (全镜像字扫描) ===")
tgt=0x020BE3F0.to_bytes(4,"little")
i=0
while True:
    i=data.find(tgt,i)
    if i<0: break
    print("  字引用 @0x%08X" % (BASE+i)); i+=1
print("\n=== 0x00103068 -> 镜像 0x020D9A44 前后 0x60 字节 ===")
for a in range(0x020D9A44-0x20, 0x020D9A44+0x60, 4):
    print("  0x%08X (ram 0x%08X): %08X" % (a, 0x00102800+(a-0x020D91DC), u32(a)))
