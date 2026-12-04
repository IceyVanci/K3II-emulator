
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def dump(a,n):
    off=a-BASE
    for i in range(0,n,16):
        chunk=IMG[off+i:off+i+16]
        print("%08X  %s  %s"%(a+i," ".join("%02X"%b for b in chunk),"".join(chr(b) if 32<=b<127 else "." for b in chunk)))
dump(0x24C6120,0x110)
