
import struct, collections
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img=open("_analysis/p0_image.bin","rb").read(); BASE=0x02000000
md=Cs(CS_ARCH_ARM, CS_MODE_ARM)
def W(a):
    o=a-BASE
    return struct.unpack_from("<I",img,o)[0] if 0<=o<=len(img)-4 else None
# 1) ldr pc loaders
loaders=collections.defaultdict(list)
for off in range(0,len(img)-3,4):
    w=struct.unpack_from("<I",img,off)[0]
    if (w & 0x0F7F0000)==0x051F0000 and (w>>28)!=0xF:
        imm=w&0xFFF; U=(w>>23)&1
        loaders[(off+BASE)+8+(imm if U else -imm)].append(((off+BASE),(w>>12)&0xF))
# 2) occurrences of 0x3001xxxx
occ=[]
for off in range(0,len(img)-3,4):
    v=struct.unpack_from("<I",img,off)[0]
    if 0x30010000<=v<0x30020000: occ.append((off+BASE,v))
def func_of(site):
    # nearest preceding 'push {..., lr}' decoding single words, limited to 0x300 back
    a=(site-4)&~3; lim=max(BASE,site-0x300)
    while a>=lim:
        w=W(a)
        if w is None: break
        for i in md.disasm(struct.pack("<I",w),a):
            if (i.mnemonic=="push" and "lr" in i.op_str) or (i.mnemonic in("stmdb","stmfd") and "lr" in i.op_str):
                return a
        a-=4
    return None
print("### CODE sites (word IS loaded by ldr pc) ###")
code=[]
for p,v in occ:
    if p in loaders:
        for site,rd in loaders[p]: code.append((site,rd,v,p))
code.sort()
for site,rd,v,p in code:
    print("  site %08X r%-2d = %08X   (pool %08X)  func~%s" % (site,rd,v,p, ("%08X"%func_of(site)) if func_of(site) else "leaf/none"))
print("\n### DATA clusters ###")
data=[(p,v) for p,v in occ if p not in loaders]
cl=[]
for p,v in data:
    if cl and p-cl[-1][-1][0]<=0x40: cl[-1].append((p,v))
    else: cl.append([(p,v)])
for c in cl:
    print("  %08X..%08X  n=%-3d  pages=%s" % (c[0][0],c[-1][0],len(c),sorted(set("%04X"%((v>>12)&0xFFFFF) for _,v in c))[:6]))
