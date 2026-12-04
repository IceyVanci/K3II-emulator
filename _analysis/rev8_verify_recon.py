
"""独立复核 key-recon 的三个关键结论。"""
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
def dis(a,n=8):
    o=[]
    for i in md.disasm(bytes(IMG[a-BASE:a-BASE+n*4]),a):
        o.append("   0x%08X  %-9s %s"%(i.address,i.mnemonic,i.op_str))
    return "\n".join(o)
print("=== 1) 0x025186F8 起 8 条（确认函数入口）===")
print(dis(0x025186F8,8))
print("")
print("=== 2) 0x026CA778 起 8 条（确认是写还是读）===")
print(dis(0x026CA778,8))
print("")
print("=== 3) 0x02518AF0 附近字符串 ===")
raw=IMG[0x02518AE0-BASE:0x02518B30-BASE]
print("   hex:", raw.hex(" "))
print("   ascii:", "".join(chr(b) if 32<=b<127 else "." for b in raw))
print("")
print("=== 4) 搜 SWITCH 相关类名 ===")
import re
for pat in (rb"[A-Za-z]*Switch[A-Za-z]*", rb"[A-Za-z]*KEY[A-Za-z]*", rb"[A-Za-z]*Key[A-Za-z]*"):
    seen=set()
    for m in re.finditer(pat, IMG):
        s=m.group(0).decode("ascii","replace")
        if 6<=len(s)<=40: seen.add(s)
    print("  %s -> %d 个: %s"%(pat.decode(),len(seen),", ".join(sorted(seen)[:14])))
