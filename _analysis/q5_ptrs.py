
import sys, struct
sys.path.insert(0,".")
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def find(v, limit=12):
    lit=struct.pack("<I",v); out=[]; i=IMG.find(lit)
    while i>=0 and len(out)<limit:
        out.append(BASE+i); i=IMG.find(lit,i+1)
    return out
for fn,name in ((0x0213EA90,"set/wait by struct"),(0x0213EBA4,"set_event"),(0x0213E97C,"wait_event"),
                (0x0213F068,"wake (0x213f068)"),(0x0213F190,"block (0x213f190)")):
    print("%-22s 0x%08X 作为字面量出现: %s" % (name, fn, [hex(x) for x in find(fn)]))
