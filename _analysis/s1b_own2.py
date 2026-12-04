import struct
IMG="_analysis/p0_image.bin"; BASE=0x02000000
data=open(IMG,"rb").read(); N=len(data)
W=[int.from_bytes(data[k*4:k*4+4],"little") for k in range(N//4)]
def wrefs(v): return [BASE+k*4 for k,w in enumerate(W) if w==v]
for v in (0x02A754AC, 0x02A730F8, 0x02A754A4, 0x02A730F0):
    print("wrefs(0x%08X) = %s" % (v, ["0x%08X"%x for x in wrefs(v)]))