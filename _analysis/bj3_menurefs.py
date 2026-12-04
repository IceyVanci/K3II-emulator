import sys, struct
sys.path.insert(0,".")
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def refs(v):
    lit=struct.pack("<I",v); out=[]; i=IMG.find(lit)
    while i>=0 and len(out)<10:
        out.append(BASE+i); i=IMG.find(lit,i+1)
    return out
def adr_refs(t):
    out=[]
    for i in range(len(IMG)//4):
        w=int.from_bytes(IMG[i*4:i*4+4],"little")
        if (w>>28)!=0xE: continue
        op=w & 0x0FEF0000
        if op not in (0x028F0000,0x024F0000): continue
        imm=w & 0xFFF; rot=((w>>8)&0xF)*2
        if rot: imm=((imm>>rot)|(imm<<(32-rot))) & 0xFFFFFFFF
        a=BASE+i*4
        t2=a+8+imm if op==0x028F0000 else a+8-imm
        if t2==t: out.append(a)
    return out
T=[0x0283798C,0x028379A4,0x02837AC8,0x028381C0,0x02835CA8,0x02835CB8]
for t in T:
    print("0x%08X  lit=%s  adr=%s" % (t,[hex(x) for x in refs(t)][:5],[hex(x) for x in adr_refs(t)][:5]))
