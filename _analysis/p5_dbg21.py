import struct, json
img=open("_analysis/p0_image.bin","rb").read(); BASE=0x02000000
def dw(lo,n):
    for k in range(0,n,16):
        a=lo+k
        print("  %08X  %s" % (a," ".join("%08X"%struct.unpack_from("<I",img,a-BASE+j)[0] for j in range(0,16,4))))
print("=== 0x029DCF80..0x029DD060 ===")
dw(0x029DCF80,0xE0)
d=json.load(open("_analysis/p5_index.json")); lit=d["lit"]
print()
print("ldr sites loading 0x029DCFC0..0x029DD060:")
for s,r,v,t in lit:
    if 0x029DCF80<=v<0x029DD080: print("   site=%08X val=%08X" % (s,v))
