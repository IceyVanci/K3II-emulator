
"""0x020D057C 是哪一类？它的 vtable 0x020D3004 里的函数是什么？"""
import sys, re
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def u32(a): return int.from_bytes(IMG[a-BASE:a-BASE+4],"little")
def name_at(ptr):
    m=re.match(rb"(\d{1,2})([A-Za-z_][A-Za-z0-9_]*)", IMG[ptr-BASE:ptr-BASE+60])
    if not m: return None
    n=int(m.group(1)); nm=m.group(2).decode("ascii")
    return nm if len(nm)==n else None
for rec in (0x020D0570, 0x020D057C, 0x020D0588, 0x020D0590):
    nm = name_at(u32(rec+4))
    print("类记录 0x%08X -> 名字 0x%08X -> %s"%(rec, u32(rec+4), nm))
print("")
print("=== vtable 0x020D3004 的函数 ===")
a=0x020D3004
for i in range(10):
    v=u32(a+i*4)
    print("   [%d] 0x%08X"%(i,v))
    if v==0: break
print("")
print("=== 0x020D3000 表项前一个 ===")
for a in range(0x020D2FE0, 0x020D3020, 4):
    print("  0x%08X: 0x%08X"%(a,u32(a)))
