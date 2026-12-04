import sys, struct
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def refs(v):
    lit=struct.pack("<I",v); out=[]; i=IMG.find(lit)
    while i>=0 and len(out)<10:
        out.append(BASE+i); i=IMG.find(lit,i+1)
    return out
def adr_refs(targets):
    hits={t:[] for t in targets}
    n=len(IMG)//4
    for i in range(n):
        w=int.from_bytes(IMG[i*4:i*4+4],"little")
        if (w>>28)!=0xE: continue
        op=w & 0x0FEF0000
        if op not in (0x028F0000,0x024F0000): continue
        imm=w & 0xFFF; rot=((w>>8)&0xF)*2
        if rot: imm=((imm>>rot)|(imm<<(32-rot))) & 0xFFFFFFFF
        a=BASE+i*4
        t=a+8+imm if op==0x028F0000 else a+8-imm
        if t in hits: hits[t].append(a)
    return hits
T=[0x027123CC,0x027123E0,0x027123F4,0x02712408,0x0271241C,0x02712434]
for t in T:
    print("0x%08X literals=%s" % (t,[hex(x) for x in refs(t)]))
h=adr_refs(T)
for t in T:
    print("0x%08X adr=%s" % (t,[hex(x) for x in h[t][:8]]))
