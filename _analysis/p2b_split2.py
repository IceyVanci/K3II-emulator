
import struct, collections, sys
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img=open("_analysis/p0_image.bin","rb").read(); BASE=0x02000000
md=Cs(CS_ARCH_ARM, CS_MODE_ARM)
def W(a):
    o=a-BASE
    return struct.unpack_from("<I",img,o)[0] if 0<=o<=len(img)-4 else None
def dec1(a):
    w=W(a)
    if w is None: return None
    for i in md.disasm(struct.pack("<I",w),a): return i
    return None
loaders=collections.defaultdict(list)
for off in range(0,len(img)-3,4):
    w=struct.unpack_from("<I",img,off)[0]
    if (w & 0x0F7F0000)==0x051F0000 and (w>>28)!=0xF:
        imm=w&0xFFF; U=(w>>23)&1
        loaders[(off+BASE)+8+(imm if U else -imm)].append(((off+BASE),(w>>12)&0xF))
occ=[]
for off in range(0,len(img)-3,4):
    v=struct.unpack_from("<I",img,off)[0]
    if 0x30010000<=v<0x30020000: occ.append((off+BASE,v))
FUNCS={}
def func_of(site):
    key=(site>>4)
    a=(site-4)&~3; lim=max(BASE,site-0x2000)
    cand=[]
    while a>=lim:
        i=dec1(a)
        if i is not None:
            m,o=i.mnemonic,i.op_str
            if (m=="push" and "lr" in o) or (m in("stmdb","stmfd") and "lr" in o): cand.append(a)
            ret = (m=="pop" and "pc" in o) or (m=="bx" and o.strip()=="lr") or (m=="mov" and o.replace(" ","")=="pc,lr")
            if ret:
                if cand: return max(cand)
                return a+4
        a-=4
    return cand[-1] if cand else None
lines=[]
for p,v in occ:
    if p in loaders:
        for site,rd in loaders[p]:
            lines.append(("CODE",site,rd,v,p,func_of(site)))
    else:
        lines.append(("DATA",None,None,v,p,None))
lines.sort(key=lambda t:(t[1] if t[1] else t[4]))
with open("_analysis/p2b_split.out.txt","w") as f:
    f.write("### CODE sites ###\n")
    for k,site,rd,v,p,fn in lines:
        if k!="CODE": continue
        f.write("site %08X r%-2d = %08X pool %08X func %s\n"%(site,rd,v,p,("%08X"%fn) if fn else "----"))
    f.write("\n### DATA occurrences (grouped) ###\n")
    data=[(p,v) for k,site,rd,v,p,fn in lines if k=="DATA"]
    cl=[]
    for p,v in sorted(data):
        if cl and p-cl[-1][-1][0]<=0x40: cl[-1].append((p,v))
        else: cl.append([(p,v)])
    for c in cl:
        f.write("cluster %08X..%08X n=%d\n"%(c[0][0],c[-1][0],len(c)))
        for p,v in c: f.write("    %08X = %08X\n"%(p,v))
    f.write("\n### PER-PAGE OFFSET MAP (code sites only) ###\n")
    pg=collections.defaultdict(set)
    for k,site,rd,v,p,fn in lines:
        if k=="CODE": pg[v&0xFFFFFFF0 if False else (v&0xFFFFF000)].add(v&0xFFF)
    for P in sorted(pg):
        offs=sorted(pg[P]); f.write("page %08X : %d distinct offsets\n  "%(P,len(offs)))
        f.write(" ".join("%03X"%o for o in offs)+"\n")
print("wrote _analysis/p2b_split.out.txt ; CODE=%d DATA=%d"%(
   sum(1 for t in lines if t[0]=="CODE"), sum(1 for t in lines if t[0]=="DATA")))
