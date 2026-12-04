import sys, struct
sys.path.insert(0,".")
IME=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
hits={}
for i in range(len(IME)//4):
    v=int.from_bytes(IME[i*4:i*4+4],"little")
    if 0x20A00000<=v<0x20D00000:
        hits.setdefault(v,[]).append(BASE+i*4)
print("literals pointing into 0x20A00000..0x20CFFFFF: %d distinct" % len(hits))
for v in sorted(hits):
    pts=hits[v]
    print("  0x%08X  x%-3d  %s" % (v,len(pts),",".join("0x%08X"%p for p in pts[:8])))
