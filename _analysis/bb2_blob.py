
import struct, re
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
N=len(IMG)
def off(a): return a-BASE
def rd(a,n):
    o=off(a)
    return IMG[o:o+n]
def hexd(a,n=96):
    b=rd(a,n)
    out=[]
    for i in range(0,len(b),16):
        chunk=b[i:i+16]
        hx=" ".join("%02X"%c for c in chunk)
        asc="".join(chr(c) if 32<=c<127 else "." for c in chunk)
        out.append("  0x%08X  %-47s  %s"%(a+i,hx,asc))
    return "\n".join(out)
print("image size 0x%X  base 0x%08X end 0x%08X"%(N,BASE,BASE+N))
print("")
print("--- hexdump around IApplication 0x020D12E2")
print(hexd(0x020D12E2,80))
print("")
print("--- hexdump at 0x020D1074 (claimed blob start)")
print(hexd(0x020D1074,96))
print("")
print("--- scan: all ASCII occurrences of key class names")
for kw in [b"CMainApplicationFactory",b"CMainApplication",b"CApplicationBase",b"IApplication",b"CAfApplication"]:
    hits=[]
    i=0
    while True:
        j=IMG.find(kw,i)
        if j<0: break
        hits.append(BASE+j)
        i=j+1
    print("%-24s %d hits: %s"%(kw.decode(),len(hits),", ".join("0x%08X"%h for h in hits[:10])))
print("")
print("--- words pointing into 0x020D1000..0x020E0000")
lo,hi=0x020D1000,0x020E0000
sites=[]
for o in range(0,N-3,4):
    v=struct.unpack_from("<I",IMG,o)[0]
    if lo<=v<hi: sites.append((BASE+o,v))
print("count=%d"%len(sites))
for s,v in sites[:40]: print("   0x%08X -> 0x%08X"%(s,v))
