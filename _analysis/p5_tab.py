import struct
img=open("_analysis/p0_image.bin","rb").read(); BASE=0x02000000
def findw(v):
    pat=struct.pack("<I",v); out=[]; i=img.find(pat)
    while i>=0:
        out.append(BASE+i); i=img.find(pat,i+1)
    return out
for v in (0xC6000000,0xC7000000,0x30018000,0x30070000,0x30012000,0x30014000):
    r=findw(v)
    print("0x%08X  %d hits: %s" % (v,len(r), " ".join("%08X"%a for a in r[:12])))
print()
# look at structs containing 0xC6000000
for a in findw(0xC6000000)[:6]:
    lo=a-16
    print("ctx %08X:" % lo, " ".join("%08X"%struct.unpack_from("<I",img,x-BASE)[0] for x in range(lo,a+24,4)))
print()
for a in findw(0x30018000)[:6]:
    lo=a-16
    print("ctx %08X:" % lo, " ".join("%08X"%struct.unpack_from("<I",img,x-BASE)[0] for x in range(lo,a+24,4)))
