
import struct, sys
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def w(addr):
    o=addr-BASE
    if o<0 or o+4>len(IMG): return None
    return struct.unpack_from("<I",IMG,o)[0]
names={
 "IApplication":0x020D12EA-1,
 "CAfApplication":0x020D13BB-1,
 "CApplicationBase":0x020D15DB-1,
 "CMainApplication":0x020D1627-1,
 "CAfApplicationFactory":0x020D1C20-1,
 "CMainApplicationFactory":0x020D1F25-1,
}
# length-prefixed: the address points at char data; length byte at -1
for k,a in names.items():
    ln=IMG[a-BASE-1]
    s=IMG[a-BASE-1:a-BASE-1+1+ln]
    print("== %s @0x%08X  prefix=%d  bytes=%r" % (k,a,ln,s[:40]))
print("")
# find word references to (name_addr-1) i.e. pointer to length-prefixed string
for k,a in names.items():
    tgt=a-1
    needle=struct.pack("<I",tgt)
    hits=[]
    i=0
    while True:
        j=IMG.find(needle,i)
        if j<0: break
        hits.append(BASE+j)
        i=j+1
    print("%-24s str@0x%08X (lenpfx@0x%08X) -> %d word refs" % (k,a,tgt,len(hits)))
    for h in hits[:12]:
        print("     0x%08X" % h)
