
"""0x0201Dxxx 可能是 Thumb 代码。分别用 ARM/Thumb 反汇编看哪个合理。"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def u32(a): return int.from_bytes(IMG[a-BASE:a-BASE+4],"little")
start=0x0201D9C0
print("=== Thumb 尝试（0x%08X 起 26 条）==="%start)
mdT=Cs(CS_ARCH_ARM,CS_MODE_THUMB)
n=0
for i in mdT.disasm(bytes(IMG[start-BASE:start-BASE+0x90]),start):
    lit=""
    if "[pc," in i.op_str:
        try:
            dd=int(i.op_str.split("[pc,")[1].split("]")[0].strip().lstrip("#"),16)
            va=((i.address+4)&~3)+dd
            v=u32(va) if BASE<=va<len(IMG)+BASE else 0
            lit="   ; [0x%08X]=0x%08X"%(va,v)
        except Exception: pass
    print("0x%08X  %-8s %s%s"%(i.address,i.mnemonic,i.op_str,lit)); n+=1
    if n>=26: break
print("")
print("=== 该区域前的 Thumb push 线索 ===")
cnt=0
for i in range(start-0x200, start, 2):
    hw=int.from_bytes(IMG[i-BASE:i-BASE+2],"little")
    if (hw & 0xFF00)==0xB500: cnt+=1
print("  0x%08X-0x%08X 内 Thumb push{lr} 半字数: %d"%(start-0x200,start,cnt))
