import struct
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def w(a): return struct.unpack("<I", IMG[a-BASE:a-BASE+4])[0]
print("=== 0x020D04C0..0x020D0600 as 32-bit words ===")
for a in range(0x020D04C0,0x020D0600,4):
    v=w(a)
    tag=""
    if 0x020D1000<=v<0x020E0000:
        o=v-BASE
        s=IMG[o:o+24].split(b"\x00")[0].decode("ascii","replace")
        tag="  -> class-str %r" % s
    elif 0x02000000<=v<0x03000000:
        tag="  -> code 0x%08X" % v
    print("   %08X: %08X%s" % (a,v,tag))
