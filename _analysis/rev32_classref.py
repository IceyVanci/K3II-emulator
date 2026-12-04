
"""找 present 类 vtable(0x02A730F8) 在镜像里的所有引用，以及类名字符串。"""
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
def u32(a): return int.from_bytes(IMG[a-BASE:a-BASE+4],"little")
print("=== 所有指向 0x02A730F8..0x02A73140 的 4 字节值 ===")
lo,hi=0x02A730F8,0x02A73140
for i in range(0,N-4,4):
    v=u32(BASE+i)
    if lo<=v<hi:
        print("   0x%08X -> 0x%08X"%(BASE+i,v))
print("")
print("=== 附近是否有类名字符串（0x02A73xxx 区）===")
def cstr(a,maxn=64):
    out=[]
    for k in range(maxn):
        b=IMG[a-BASE+k]
        if b==0: break
        out.append(chr(b) if 32<=b<127 else ".")
    return "".join(out)
for a in range(0x02A73000,0x02A73400,4):
    v=u32(a)
    if 0x02000000<=v<0x03000000:
        s=cstr(v)
        if s and s.isprintable() and len(s)>=4:
            print("   0x%08X -> 0x%08X  %r"%(a,v,s))
print("")
print("=== 0x02A730F8 之前 0x60 字节（看 vtable 头/类型信息）===")
for a in range(0x02A73098,0x02A73100,4):
    v=u32(a)
    tag=""
    if 0x02000000<=v<0x03000000:
        s=cstr(v,tag and 32 or 32)
        tag="  %r"%s if s and s.isprintable() and len(s)>=3 else ""
    print("   0x%08X: 0x%08X%s"%(a,v,tag))
