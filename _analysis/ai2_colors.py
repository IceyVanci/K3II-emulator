import sys, struct
sys.path.insert(0,".")
IME=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
for val in (0x00FF00FF,0x00008000,0x00004000,0x00010000,0x00000100):
    lit=struct.pack("<I",val); out=[]; i=IME.find(lit)
    while i>=0 and len(out)<12:
        out.append(BASE+i); i=IME.find(lit,i+1)
    print("0x%08X referenced at: %s" % (val,[hex(x) for x in out]))
