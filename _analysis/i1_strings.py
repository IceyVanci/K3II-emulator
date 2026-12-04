
import sys, struct
sys.path.insert(0,".")
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
for s in (b"INIT\x00", b"EMTsk\x00", b"EMTsk", b"INIT"):
    hits=[]
    i=IMG.find(s)
    while i>=0 and len(hits)<8:
        hits.append(BASE+i); i=IMG.find(s,i+1)
    print("%-8r -> %s" % (s, [hex(h) for h in hits]))
print()
# 找这些地址作为字面量的引用点
for addr in (0x02614458, 0x022E7B38):
    lit=struct.pack("<I", addr)
    refs=[]; i=IMG.find(lit)
    while i>=0 and len(refs)<10:
        refs.append(BASE+i); i=IMG.find(lit,i+1)
    print("入口字面量 0x%08X 出现在: %s" % (addr, [hex(r) for r in refs]))
