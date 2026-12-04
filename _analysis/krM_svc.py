
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
hits={}
for o in range(0,N-3,4):
    w=struct.unpack_from("<I",IMG,o)[0]
    if (w & 0xFF000000)==0xEF000000:
        hits.setdefault(w & 0xFF,[]).append(BASE+o)
for n in sorted(hits):
    print("svc #%-3d x%-5d 地址: %s"%(n,len(hits[n]),", ".join("0x%08X"%a for a in hits[n][:8])))
