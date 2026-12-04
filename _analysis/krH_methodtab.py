
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
def u32(a):
    o=a-BASE
    return struct.unpack_from("<I",IMG,o)[0] if 0<=o<=N-4 else None
def txt(a,n=40):
    o=a-BASE
    return "".join(chr(c) if 32<=c<127 else "." for c in IMG[o:o+n]) if 0<=o<N else ""
hits={}
for o in range(0,N-3,4):
    w=struct.unpack_from("<I",IMG,o)[0]
    if 0x02518400<=w<0x02519400:
        hits.setdefault((w)&~0x3,[]).append(BASE+o)
print("=== 指向端口类代码区 (0x02518400..0x02519400) 的数据字 ===")
for t,addrs in sorted(hits.items()):
    print("  0x%08X <- %s"%(t, ", ".join("0x%08X"%a for a in addrs[:6])))
print("")
print("=== 0x02518B10 附近是否有方法表 ===")
for t in (0x02518B10,0x02518B84,0x02518BEC,0x02518734,0x025186FC,0x025188D0,0x025189A8,0x02518934):
    a=hits.get(t,[])
    print("  0x%08X 出现在数据里: %s"%(t, ["0x%08X"%x for x in a[:6]] or "无"))
