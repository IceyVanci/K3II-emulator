
"""谁构造/初始化 present 对象族？"""
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
def u32(a): return int.from_bytes(IMG[a-BASE:a-BASE+4],"little")
def callers(t):
    hits=[]
    for a in range(BASE,BASE+N-4,4):
        w=u32(a)
        if (w>>24)&0x0F==0x0B:
            imm=w&0xFFFFFF
            if imm&0x800000: imm-=0x1000000
            if a+8+(imm<<2)==t: hits.append(a)
    return hits
def ptrs(t):
    pat=struct.pack("<I",t); out=[]; i=0
    while True:
        j=IMG.find(pat,i)
        if j<0: break
        out.append(BASE+j); i=j+1
    return out
def encl(a):
    for d in range(4,0xC00,4):
        w=u32(a-d)
        if (w&0xFFFF0000)==0xE92D0000 and (w&0x4000): return a-d
    return None
for t in (0x02714B24,0x02714BDC,0x02714C1C,0x02714C5C,0x0272844,0x02794750,0x027B2D90):
    cs=callers(t); ps=ptrs(t)
    print("0x%08X:"%t)
    print("   BL: %s"%( ", ".join("0x%08X(函数%s)"%(c,("0x%08X"%encl(c)) if encl(c) else "?") for c in cs[:8]) or "无"))
    print("   指针: %s"%( ", ".join("0x%08X"%x for x in ps[:8]) or "无"))
print("")
print("=== 0x02A730F8（present vtable 基址）的指针引用 ===")
print("   ", ", ".join("0x%08X"%x for x in ptrs(0x02A730F8)) or "无")
print("=== 0x02714FB4 附近字面量（构造函数取的 vtable 地址）===")
for a in range(0x02714FA8,0x02714FC8,4):
    print("   0x%08X: 0x%08X"%(a,u32(a)))
