
"""0x020D032C 是哪个类？0x02048E80 是它的哪个方法？"""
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
print("=== 表项 0x020D2800 所属类 ===")
rec=0x020D032C
print("   类记录 0x%08X: 前两字 = 0x%08X 0x%08X"%(rec,u32(rec),u32(rec+4)))
for probe in (rec, rec+4, rec-4):
    nm=name_at(u32(probe+4))
    print("     记录 0x%08X -> 名字 %s"%(probe, nm))
print("")
print("=== 0x02048E80 在该 vtable 里的槽位 ===")
base=0x020D2804
for i in range(8):
    v=u32(base+i*4)
    mark="  <<< 顶层初始化" if v==0x02048E80 else ""
    print("   [%d] 0x%08X%s"%(i,v,mark))
    if v==0: break
