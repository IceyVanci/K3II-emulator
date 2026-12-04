
import struct, sys, collections
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img=open("_analysis/p0_image.bin","rb").read(); BASE=0x02000000
md=Cs(CS_ARCH_ARM, CS_MODE_ARM)
def W(a):
    o=a-BASE
    if o<0 or o+4>len(img): return None
    return struct.unpack_from("<I",img,o)[0]
# index: all ARM "ldr rd,[pc,#imm]" candidates
loaders=collections.defaultdict(list)
for off in range(0,len(img)-3,4):
    w=struct.unpack_from("<I",img,off)[0]
    if (w & 0x0F7F0000)==0x051F0000:
        cond=w>>28
        if cond==0xF: continue
        imm=w&0xFFF; U=(w>>23)&1
        tgt=(off+BASE)+8+(imm if U else -imm)
        rd=(w>>12)&0xF
        loaders[tgt].append((off+BASE,rd))
def func_start(site, back=0x600):
    a=(site-4)&~3
    lim=max(BASE,site-back)
    while a>=lim:
        w=W(a)
        if w is None: break
        for i in md.disasm(struct.pack("<I",w),a):
            if i.mnemonic=="push" and "lr" in i.op_str: return a,i.op_str
            if i.mnemonic in ("stmdb","stmfd") and "lr" in i.op_str: return a,i.op_str
        a-=4
    return None,None
def report(vals):
    for v in vals:
        L=loaders.get(v,[])
        print("\n%08X : %d literal-load site(s)" % (v,len(L)))
        for site,rd in sorted(L):
            fs,fp=func_start(site)
            print("    site %08X (r%d)  func-> %s %s" % (site,rd, ("%08X"%fs) if fs else "?", fp or ""))
if __name__=="__main__":
    args=[int(x,16) for x in sys.argv[1:]]
    report(args)
