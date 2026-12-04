import sys, struct
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def scan_adr(targets):
    hits={t:[] for t in targets}
    n=len(IMG)//4
    for i in range(n):
        w=int.from_bytes(IMG[i*4:i*4+4],"little")
        cond=w>>28
        if cond!=0xE: continue
        op=w & 0x0FEF0000
        if op not in (0x028F0000,0x024F0000): continue
        imm=w & 0xFFF
        rot=((w>>8)&0xF)*2
        if rot: imm=((imm>>rot)|(imm<<(32-rot))) & 0xFFFFFFFF
        a=BASE+i*4
        t=a+8+imm if op==0x028F0000 else a+8-imm
        if t in hits: hits[t].append(a)
    return hits
T=[0x025C9E41,0x02835CB3,0x02835CC1,0x027A581C,0x02603709,0x027A64CA,0x02734C57]
h=scan_adr(T)
for t in T:
    print("0x%08X <- %s" % (t,[hex(x) for x in h[t][:8]] or "none"))
