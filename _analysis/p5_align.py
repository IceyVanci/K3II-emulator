import struct
img=open("_analysis/p0_image.bin","rb").read(); BASE=0x02000000
def stats(v):
    pat=struct.pack("<I",v); al=[]; un=[]; i=img.find(pat)
    while i>=0:
        (al if (i%4==0) else un).append(BASE+i); i=img.find(pat,i+1)
    return al,un
for v in (0xC6000000,0xC7000000,0x30018000,0x30070000,0x30012000,0xD0014000):
    al,un=stats(v)
    print("0x%08X  aligned=%d %s   unaligned=%d" % (v,len(al),["%08X"%a for a in al[:10]],len(un)))
