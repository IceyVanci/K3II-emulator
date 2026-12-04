
"""假设：文件尾段（file 0x1000000 起）是加载到 0x0100F000 的 Thumb 代码段。"""
import sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
tail=IMG[0x1000000:]
print("尾段长度 0x%X (%d)"%(len(tail),len(tail)))
print("前 96 字节: %s"%tail[:96].hex(" "))
print("")
# Thumb push {...,lr} = 0xB5xx
cnt=0
for i in range(0,len(tail)-2,2):
    hw=int.from_bytes(tail[i:i+2],"little")
    if (hw & 0xFF00)==0xB500: cnt+=1
print("Thumb push{l r} 半字数量: %d"%cnt)
# ARM push
cnt2=0
for i in range(0,len(tail)-4,4):
    w=int.from_bytes(tail[i:i+4],"little")
    if (w&0xFFFF0000)==0xE92D0000 and (w&0x4000): cnt2+=1
print("ARM push{...,lr} 数量: %d"%cnt2)
print("")
print("=== 若加载到 0x0100F000，从偏离头部较远处开始反汇编（Thumb）===")
mdT=Cs(CS_ARCH_ARM,CS_MODE_THUMB)
for start in (0x120,0x400,0x1000):
    print("--- 偏移 0x%X ---"%start)
    n=0
    for i in mdT.disasm(tail[start:start+48],0x0100F000+start):
        print("   0x%08X  %-8s %s"%(i.address,i.mnemonic,i.op_str)); n+=1
        if n>=10: break
    print("")
print("=== 头部文本 ===")
print("  ", "".join(chr(b) if 32<=b<127 else "." for b in tail[:160]))
