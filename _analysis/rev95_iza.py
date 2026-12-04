
"""找 IO_IZA 的基地址：dump 函数会引用寄存器名字符串，并从字面量池取基址。"""
import sys, struct, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
def u32(a): return int.from_bytes(IMG[a-BASE:a-BASE+4],"little")
def ptrs(t):
    pat=struct.pack("<I",t); out=[]; k=0
    while True:
        j=IMG.find(pat,k)
        if j<0: break
        out.append(BASE+j); k=j+1
    return out
# IO_IZA 字符串地址
s_off=IMG.find(b"IO_IZA.IZACTL0")
s_addr=BASE+s_off
print("字符串 'IO_IZA.IZACTL0' @0x%08X"%s_addr)
refs=ptrs(s_addr)
print("引用它的字面量位置: %s"%(", ".join("0x%08X"%r for r in refs) or "无"))
print("")
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
for r in refs[:3]:
    start=r & ~3
    print("=== 引用点 0x%08X 所在函数附近（从 0x%08X 起 30 条）==="%(r, start-0x80))
    n=0
    for i in md.disasm(bytes(IMG[start-0x80-BASE:start-0x80-BASE+0x140]), start-0x80):
        lit=""
        if "[pc," in i.op_str:
            try:
                dd=int(i.op_str.split("[pc,")[1].split("]")[0].strip().lstrip("#"),16)
                va=i.address+8+(dd if dd<0x800 else dd-0x1000)
                v=u32(va) if BASE<=va<BASE+N else 0
                lit="   ; [0x%08X]=0x%08X"%(va,v)
            except Exception: pass
        print("0x%08X  %-9s %s%s"%(i.address,i.mnemonic,i.op_str,lit)); n+=1
        if n>=30: break
    print("")
