
"""确认 0x02714D8C / 0x0279554C 是否在 vtable 里（数据指针）。"""
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def u32(a): return int.from_bytes(IMG[a-BASE:a-BASE+4],"little")
def ptr_refs(t):
    pat=struct.pack("<I",t); out=[]; i=0
    while True:
        j=IMG.find(pat,i)
        if j<0: break
        out.append(BASE+j); i=j+1
    return out
for t in (0x02714D8C,0x0279554C,0x024B70D4,0x024B72C0,0x02795324,0x024F4044):
    pr=ptr_refs(t)
    print("0x%08X 指针引用(%d): %s"%(t,len(pr), ", ".join("0x%08X"%x for x in pr[:8]) or "无"))
print("")
print("=== 0x02714DB0 所在函数：向上找 prologue ===")
def enc(a):
    for d in range(4,0x800,4):
        w=u32(a-d)
        if (w & 0xFFFF0000)==0xE92D0000 and (w & 0x4000): return a-d
    return None
print("  0x02714DB0 的 prologue 候选: %s"%(("0x%08X"%enc(0x02714DB0)) if enc(0x02714DB0) else "?"))
print("")
print("=== 0x02795324 起 20 条（LV 侧提交后调用）===")
from capstone import *
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
n=0
for i in md.disasm(bytes(IMG[0x02795324-BASE:0x02795324-BASE+0x100]),0x02795324):
    lit=""
    if "[pc," in i.op_str:
        try:
            dd=int(i.op_str.split("[pc,")[1].split("]")[0].strip().lstrip("#"),16)
            va=i.address+8+(dd if dd<0x800 else dd-0x1000)
            lit="   ; [0x%08X]=0x%08X"%(va,u32(va))
        except Exception: pass
    print("0x%08X  %-9s %s%s"%(i.address,i.mnemonic,i.op_str,lit)); n+=1
    if n>=20: break
