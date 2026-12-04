import sys, collections
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
LO,HI=0x02835000,0x0283A000
locs=collections.Counter()
for i in range(len(IMG)//4):
    v=int.from_bytes(IMG[i*4:i*4+4],"little")
    if LO<=v<HI: locs[BASE+i*4]+=1
print("words whose value points into 0x02835000..0x02839FFF: %d" % len(locs))
for a in sorted(locs)[:40]:
    print("   0x%08X" % a)
