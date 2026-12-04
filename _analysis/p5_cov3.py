BASE=0x02000000
BIT=open("_analysis/p5_bitmap.bin","rb").read()
def ex(a):
    i=(a-BASE)>>2
    return bool(BIT[i>>3]&(1<<(i&7))) if 0<=i<len(BIT)*8 else False
def cov(lo,hi): return sum(1 for a in range(lo,hi,4) if ex(a))
for lo,hi,l in [(0x02E80000,0x02EC0000,"FAT/exFAT module (0xAA55 checks)"),
                (0x029D0000,0x029F0000,"exFAT/string blob"),
                (0x025C0000,0x025C1000,"0xD0014000 thunks head"),
                (0x02544000,0x02547000,"0x30018000 user"),
                (0x025C8000,0x025C9000,"0xD0014000 thunk area2")]:
    print("  %-38s %08X..%08X exec=%d" % (l,lo,hi,cov(lo,hi)))
print()
pv=[]
for k,b in enumerate(BIT):
    if b:
        for j in range(8):
            if b&(1<<j): pv.append((BASE+((k*8+j)<<2))&~0xFFF)
print("max executed page: %08X   min: %08X   pages: %d" % (max(pv),min(pv),len(set(pv))))
print("distinct executed words:", sum(bin(b).count("1") for b in BIT))
