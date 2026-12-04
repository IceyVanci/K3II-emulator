import struct, re
img=open("_analysis/p0_image.bin","rb").read(); BASE=0x02000000
def dw(lo,n):
    for k in range(0,n,16):
        a=lo+k
        print("  %08X  %s" % (a," ".join("%08X"%struct.unpack_from("<I",img,a-BASE+j)[0] for j in range(0,16,4))))
def ds(lo,hi):
    for m in re.finditer(rb"[\x20-\x7e]{4,}", img[lo-BASE:hi-BASE]):
        print("   0x%08X  %s" % (lo+m.start(), m.group().decode('latin1')[:100]))
print("=== strings around 0x02546400 ===");  ds(0x025463C0,0x02546520)
print("=== table 0x0297E400..0x0297E4C0 ==="); dw(0x0297E400,0xC0)
print("=== table 0x02450560..0x02450600 ==="); dw(0x02450560,0xA0)
