BASE=0x02000000
BIT=open("_analysis/p5_bitmap.bin","rb").read()
def ex(a):
    i=(a-BASE)>>2
    return bool(BIT[i>>3]&(1<<(i&7))) if 0<=i<len(BIT)*8 else False
for a in (0x02E85CAC,0x02E89168,0x02EBC40C,0x02EBC5BC,0x02EBC610,0x02EBC6F8,0x02EBD4B8):
    print("  0x%08X executed=%s" % (a,ex(a)))
# what runs in 0x02E80000..0x02EC0000 ?
runs=[];s=None;p=None
for a in range(0x02E80000,0x02EC0000,4):
    if ex(a):
        if s is None: s=a
        p=a
    else:
        if s is not None: runs.append((s,p)); s=None
print("runs:", len(runs))
for a,b in runs[:20]: print("    %08X..%08X (%d)" % (a,b,((b-a)>>2)+1))
