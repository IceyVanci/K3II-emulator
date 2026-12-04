
"""重建 类 → 函数表 映射（名字长度可能是两位数）。"""
import sys, io, re
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
def u32(a):
    if not (BASE <= a < BASE+N): return None
    return int.from_bytes(IMG[a-BASE:a-BASE+4],"little")
def name_at(ptr):
    if ptr is None or not (0x020D1000 <= ptr < 0x020D2800): return None
    m=re.match(rb"(\d{1,2})([A-Za-z_][A-Za-z0-9_]*)", IMG[ptr-BASE:ptr-BASE+60])
    if not m: return None
    n=int(m.group(1)); nm=m.group(2).decode("ascii")
    return nm if len(nm)==n else None

rows=[]
a=0x020D2FF0
while a < 0x020D5000:
    v=u32(a)
    if v is None: break
    nm=name_at(u32(v+4)) if v else None   # 记录 = {哨兵/链, 类名指针}
    if nm:
        fns=[]; b=a+4
        while True:
            f=u32(b)
            if f is None: break
            if f==0: b+=4; break
            if not (0x02000200 <= f < 0x020D0000): break
            fns.append(f); b+=4
        rows.append((a,nm,fns)); a=b
    else:
        a+=4
print("解析出 %d 条「类 → 函数表」记录"%len(rows))
print("")
TARGETS=["CSwitchService","CDisplayService","CMatrixSwitchService","COperationDial","CGPIODriver","CStatusLcdDriver","CDisplayDataManager","CSwitchServiceFactory","ISwitch","INotifySwitch","COperationMode","CProLvdsUnit"]
for addr,name,fns in rows:
    if name in TARGETS:
        print("%-22s 表项 0x%08X  函数 %d 个"%(name,addr,len(fns)))
        print("      " + " ".join("0x%08X"%f for f in fns[:12]))
        print("")
lines=["# 类 → 函数指针表（固件注册表 @0x020D2FF0 起，2026-12-01 06:20 重建）","",
       "格式：每条记录 = {类名记录地址, 函数指针..., 0}。","",
       "| 类 | 表项地址 | 函数数 | 前 8 个函数 |","|---|---|---|---|"]
for addr,name,fns in rows:
    lines.append("| %s | 0x%08X | %d | %s |"%(name,addr,len(fns),", ".join("0x%08X"%f for f in fns[:8])))
io.open("_analysis/_vtablemap.md","w",encoding="utf-8",newline="\n").write("\n".join(lines)+"\n")
print("已写 _analysis/_vtablemap.md（%d 条）"%len(rows))
