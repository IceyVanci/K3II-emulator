import sys, struct
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def refs(v):
    lit=struct.pack("<I",v); out=[]; i=IMG.find(lit)
    while i>=0 and len(out)<10:
        out.append(BASE+i); i=IMG.find(lit,i+1)
    return out
for name,addr in (("MENU",0x025C9E41),("MENU2",0x02835CB3),("Cancel",0x027A581C),("Playback",0x02603709),("Version",0x0273_4C57)):
    if isinstance(addr,str): continue
    print("%-10s @0x%08X referenced at %s" % (name,addr,[hex(x) for x in refs(addr)]))
