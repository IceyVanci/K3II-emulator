
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
def u32(a):
    o=a-BASE
    return struct.unpack_from("<I",IMG,o)[0] if 0<=o<=N-4 else None
def txt(a,n=60):
    o=a-BASE
    return "".join(chr(c) if 32<=c<127 else "." for c in IMG[o:o+n]) if 0<=o<N else ""
targets={0x020D96AC:"10CDpuDriver",0x020D97FA:"N10CDpuDriver8CDpuPortE",0x020D1798:"17CDpuDriverFactory"}
print("=== 谁引用了这些类名串 ===")
for o in range(0,N-3,4):
    w=struct.unpack_from("<I",IMG,o)[0]
    if w in targets:
        a=BASE+o
        print("  0x%08X -> %s"%(a,targets[w]))
        for k in range(-16,20,4):
            v=u32(a+k)
            extra=""
            if v and 0x02000000<=v<0x03000000:
                s=txt(v,32)
                if sum(1 for c in s[:16] if 32<=ord(c)<127)>=6: extra="  '%s'"%s
            print("       %+4d 0x%08X = 0x%08X%s"%(k,a+k,v or 0,extra))
