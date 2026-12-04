
"""验证：文件尾部 0x1000000.. 的那 61KB 是否是 0x01000000 段（含 0x010026D8）。"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
print("文件大小: 0x%X (%d)"%(len(IMG),len(IMG)))
print("尾段起点 0x1000000，长度 0x%X"%(len(IMG)-0x1000000))
tail=IMG[0x1000000:]
print("尾段前 64 字节: %s"%tail[:64].hex(" "))
print("尾段非零字节数: %d / %d"%(sum(1 for b in tail if b), len(tail)))
print("")
# 假设尾段加载到 0x01000000
def at(addr):
    off=addr-0x01000000
    if 0<=off<len(tail): return tail[off:off+32]
    return None
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
for a in (0x010026D8,0x01002784,0x010033BC,0x01000000,0x01000010):
    b=at(a)
    if b is None:
        print("0x%08X: 超出尾段"%a); continue
    print("0x%08X  字节: %s"%(a, b[:16].hex(" ")))
    n=0
    for i in md.disasm(b,a):
        print("     0x%08X  %-9s %s"%(i.address,i.mnemonic,i.op_str)); n+=1
        if n>=6: break
    if n==0: print("      (不可解码为 ARM)")
    print("")
print("=== 尾段里找 push{...,lr} 的数量（粗估函数数）===")
import struct
cnt=0
for i in range(0,len(tail)-4,4):
    w=int.from_bytes(tail[i:i+4],"little")
    if (w&0xFFFF0000)==0xE92D0000 and (w&0x4000): cnt+=1
print("  %d 个"%cnt)
