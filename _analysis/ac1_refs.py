import sys, struct
sys.path.insert(0,".")
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
for v in (0x403080C8,0x403080D0,0x40A07008):
    lit=struct.pack("<I",v); out=[]; i=IMG.find(lit)
    while i>=0 and len(out)<20:
        out.append(BASE+i); i=IMG.find(lit,i+1)
    print("0x%08X referenced at: %s" % (v,[hex(x) for x in out]))
