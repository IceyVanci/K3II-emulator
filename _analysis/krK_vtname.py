
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
def u32(a):
    o=a-BASE
    return struct.unpack_from("<I",IMG,o)[0] if 0<=o<=N-4 else None
def txt(a,n=56):
    o=a-BASE
    return "".join(chr(c) if 32<=c<127 else "." for c in IMG[o:o+n]) if 0<=o<N else ""
for vt in (0x02A5BDB0,0x02A5BDC4,0x02A5828C,0x02A582A8,0x02A5FCB4):
    refs=[]
    for o in range(0,N-3,4):
        if struct.unpack_from("<I",IMG,o)[0]==vt: refs.append(BASE+o)
    print("虚表 0x%08X 被 %d 处引用: %s"%(vt,len(refs),["0x%08X"%r for r in refs[:6]]))
    for r in refs[:3]:
        for k in range(-12,16,4):
            v=u32(r+k); extra=""
            if v and 0x02000000<=v<0x03000000:
                s=txt(v,40)
                if sum(1 for c in s[:26] if 32<=ord(c)<127)>=12: extra="  '%s'"%s
            if extra: print("      %+4d 0x%08X = 0x%08X%s"%(k,r+k,v,extra))
