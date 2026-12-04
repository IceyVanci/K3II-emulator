
"""找 "Development Menu" 系列字符串的引用，定位开发菜单入口。"""
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
def find(v):
    nd=struct.pack("<I",v); out=[]; i=0
    while True:
        j=IMG.find(nd,i)
        if j<0: break
        out.append(BASE+j); i=j+1
    return out
# 先找每段 "Development Menu" 字符串的起点
for kw in (b"Development Menu1", b"Development Menu2", b"Development Menu5", b"OPEN_DEBUG_MENU", b"Icon Test", b"SW_DEBUG_MENU EN"):
    j=IMG.find(kw)
    print("%-24s 起始 0x%08X"%(kw.decode(), BASE+j if j>=0 else 0))
print("")
# 这些串多半在结构里，先看它们前面是否有指向自身的指针表
for kw in (b"Development Menu1", b"OPEN_DEBUG_MENU"):
    j=IMG.find(kw)
    if j<0: continue
    a=BASE+j
    print("=== %s @0x%08X 前面 64 字节（可能是结构头）==="%(kw.decode(),a))
    print("   ",IMG[j-64:j].hex(" "))
    print("   ",IMG[j:j+64].hex(" "))
    print("")
# 搜索引用该地址的字面量
for kw in (b"Development Menu1", b"Development Menu2"):
    j=IMG.find(kw); a=BASE+j
    for delta in (0, -8, -16, -32, -64):
        s=find(a+delta)
        if s: print("引用 0x%08X 的字面量位置: %s"%(a+delta, ", ".join("0x%08X"%x for x in s[:5])))
