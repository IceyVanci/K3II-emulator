
"""解析「类记录 → 函数指针表」的注册表，建立 类 → vtable → 代码 的映射。"""
import sys, io
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
def u32(a):
    if not (BASE <= a < BASE+N): return None
    return int.from_bytes(IMG[a-BASE:a-BASE+4],"little")

# 1) 建 类记录地址 -> 类名
name2rec={}; rec2name={}
pos=0x020D0300-BASE
end=0x020D0F00-BASE
i=pos
while i < end-4:
    a=BASE+i
    w0=u32(a); w1=u32(a+4)
    if w0 is not None and w1 is not None and 0x020D1000 <= w1 < 0x020D2800:
        # w1 是类名指针，读长度+名字
        try:
            ln=int(chr(IMG[w1-BASE]))
        except Exception:
            ln=None
        if ln:
            nm=IMG[w1-BASE+1:w1-BASE+1+ln].decode("ascii","replace")
            rec2name[a]=nm
            name2rec.setdefault(nm,a)
        i += 8
    else:
        i += 4
print("识别出 %d 个类记录"%len(rec2name))

# 2) 解析 0x020D2FF0 起的函数指针表
rows=[]
a=0x020D2FF0
while a < 0x020D5000:
    v=u32(a)
    if v is None: break
    if v in rec2name:
        fns=[]
        b=a+4
        while True:
            f=u32(b)
            if f is None: break
            if f==0: b+=4; break
            if not (0x02000000 <= f < 0x02010000 or 0x02000000 <= f < 0x02010000):
                if not (0x02000200 <= f < 0x020D0000):
                    break
            fns.append(f); b+=4
        rows.append((a, rec2name[v], fns))
        a=b
    else:
        a+=4
print("解析出 %d 条「类 → 函数表」记录"%len(rows))
print("")
lines=["# 类 → 函数指针表（固件注册表 @0x020D2FF0 起）","","| 类 | 记录地址 | 函数数 | 前几个函数 |","|---|---|---|---|"]
for addr,name,fns in rows:
    lines.append("| %s | 0x%08X | %d | %s |"%(name,addr,len(fns),", ".join("0x%08X"%f for f in fns[:4])))
io.open("_analysis/_vtablemap.md","w",encoding="utf-8",newline="\n").write("\n".join(lines)+"\n")
print("已写 _analysis/_vtablemap.md")
print("")
# 3) 目标类
TARGETS={"CSwitchService","CDisplayService","CMatrixSwitchService","COperationDial","CGPIODriver","CStatusLcdDriver","CDisplayDataManager","ISwitch"}
for addr,name,fns in rows:
    if name in TARGETS:
        print("%-22s 记录 0x%08X  函数 %d 个:"%(name,addr,len(fns)))
        for k,f in enumerate(fns[:12]):
            print("     [%2d] 0x%08X"%(k,f))
        print("")
