
import struct, collections
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
def dev(v):
    return ((0xC0000000<=v<0xE0000000) or (0x20000000<=v<0x21000000) or
            (0x30000000<=v<0x31000000) or (0xF8000000<=v<0xFFFF0000) or
            (0xCF000000<=v<0xCF010000))
found=collections.defaultdict(list)
for a in range(BASE,BASE+N-8,4):
    o=a-BASE
    w=struct.unpack_from("<I",IMG,o)[0]
    if (w & 0x0F7F0000)!=0x051F0000: continue
    if ((w>>12)&0xF)==0xF: continue
    if (w>>23)&1: lit=a+8+(w & 0xFFF)
    else: continue
    lo=lit-BASE
    if lo<0 or lo>N-4: continue
    v=struct.unpack_from("<I",IMG,lo)[0]
    if dev(v) and (v & 0xFFF)==0:
        found[v].append(a)
print("page-aligned device-space literals loaded by ldr rX,[pc,#imm]: %d distinct"%len(found))
for v in sorted(found, key=lambda x:-len(found[x])):
    sites=found[v]
    regs=collections.Counter("0x%05X"%(s>>16) for s in sites)
    print("  0x%08X  x%-3d  sites %-40s regions %s"%(v,len(sites),
        ", ".join("0x%08X"%s for s in sites[:3]), dict(regs.most_common(4))))
