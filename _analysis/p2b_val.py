
import struct, sys, collections
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img=open("_analysis/p0_image.bin","rb").read(); BASE=0x02000000
md=Cs(CS_ARCH_ARM, CS_MODE_ARM)
def W(a):
    o=a-BASE
    if o<0 or o+4>len(img): return None
    return struct.unpack_from("<I",img,o)[0]
loaders=collections.defaultdict(list)
for off in range(0,len(img)-3,4):
    w=struct.unpack_from("<I",img,off)[0]
    if (w & 0x0F7F0000)==0x051F0000:
        if (w>>28)==0xF: continue
        imm=w&0xFFF; U=(w>>23)&1
        tgt=(off+BASE)+8+(imm if U else -imm)
        loaders[tgt].append(((off+BASE),(w>>12)&0xF))
def fstart(site, back=0x800):
    a=(site-4)&~3; lim=max(BASE,site-back)
    while a>=lim:
        w=W(a)
        if w is None: return None,None
        for i in md.disasm(struct.pack("<I",w),a):
            if i.mnemonic=="push" and "lr" in i.op_str: return a,i.op_str
        a-=4
    return None,None
def find_val(v):
    out=[]
    for off in range(0,len(img)-3,4):
        if struct.unpack_from("<I",img,off)[0]==v: out.append(off+BASE)
    return out
def report(vals):
    for v in vals:
        locs=find_val(v)
        print("\n### value %08X  x%d occurrence(s)" % (v,len(locs)))
        for p in locs:
            L=loaders.get(p,[])
            if L:
                for site,rd in sorted(L):
                    fs,fp=fstart(site)
                    print("    pool %08X  <- ldr r%d at %08X   func %s %s" % (p,rd,site,("%08X"%fs) if fs else "?",fp or ""))
            else:
                print("    pool/data %08X  (no ARM ldr pc-loader; raw data word)" % p)
if __name__=="__main__":
    report([int(x,16) for x in sys.argv[1:]])
