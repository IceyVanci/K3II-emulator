
"""修正：类记录是 {name_ptr, next_ptr}，名字在 +0。重建 类 → 函数表 映射。"""
import sys, io
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
def u32(a):
    if not (BASE <= a < BASE+N): return None
    return int.from_bytes(IMG[a-BASE:a-BASE+4],"little")
def name_at(ptr):
    if ptr is None or not (0x020D1000 <= ptr < 0x020D2800): return None
    try:
        ln=int(chr(IMG[ptr-BASE]))
    except Exception:
        return None
    nm=IMG[ptr-BASE+1:ptr-BASE+1+ln].decode("ascii","replace")
    return nm if nm.isprintable() and ln>=3 else None

rows=[]; missing=0
a=0x020D2FF0
while a < 0x020D5000:
    v=u32(a)
    if v is None: break
    nm=name_at(u32(v)) if v else None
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
        missing+=1; a+=4
print("解析出 %d 条「类 → 函数表」记录（跳过多余字 %d 个）"%(len(rows),missing))
print("")
TARGETS={"CSwitchService","CDisplayService","CMatrixSwitchService","COperationDial","CGPIODriver","CStatusLcdDriver","CDisplayDataManager","CSwitchServiceFactory","ISwitch","INotifySwitch","COperationMode"}
for addr,name,fns in rows:
    if name in TARGETS:
        print("%-20s 表项 0x%08X  函数 %d 个"%(name,addr,len(fns)))
        for k,f in enumerate(fns[:14]):
            print("     [%2d] 0x%08X"%(k,f))
        print("")
lines=["# 类 → 函数指针表（固件注册表，2026-12-01 06:15 重建）","",
       "格式：每条记录 = 类名记录地址 + 若干函数指针 + 0 终止。","",
       "| 类 | 表项地址 | 函数数 | 函数 |","|---|---|---|---|"]
for addr,name,fns in rows:
    lines.append("| %s | 0x%08X | %d | %s |"%(name,addr,len(fns),", ".join("0x%08X"%f for f in fns[:8])))
io.open("_analysis/_vtablemap.md","w",encoding="utf-8",newline="\n").write("\n".join(lines)+"\n")
print("已写 _analysis/_vtablemap.md（%d 条）"%len(rows))
