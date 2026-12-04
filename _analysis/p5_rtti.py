import struct
img = open("_analysis/p0_image.bin","rb").read(); BASE=0x02000000; END=BASE+len(img)
def words_eq(v):
    out=[]
    pat=struct.pack("<I", v)
    i=img.find(pat)
    while i>=0:
        out.append(BASE+i); i=img.find(pat, i+1)
    return out
for t in (0x020D192B, 0x020D9768, 0x020D1C68, 0x020D2143, 0x020D2298, 0x020D1319, 0x020D13DD):
    r=words_eq(t)
    print("0x%08X (%s) referenced by words at: %s" % (t, img[t-BASE:t-BASE+22].decode('latin1'), ["%08X"%a for a in r[:8]]))
    for a in r[:4]:
        # dump surrounding as words
        lo=a-16
        print("     ctx %08X: %s" % (lo, " ".join("%08X"%struct.unpack_from("<I",img,x-BASE)[0] for x in range(lo, a+20, 4))))
