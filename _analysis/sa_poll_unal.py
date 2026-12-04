# -*- coding: utf-8 -*-
import struct
BASE = 0x02000000
img = open("_analysis/p0_image.bin","rb").read()
N=len(img)
def scan(v):
    b=struct.pack("<I",v); out=[]; i=img.find(b)
    while i>=0:
        out.append((BASE+i, "aligned" if i%4==0 else "UNALIGNED"))
        i=img.find(b,i+1)
    return out
for v in (0x02704028,0x02704029,0x0270402B,0x02704044,0x02704045,0x02703F98,0x02703F99,
          0x02703F88,0x02703F89):
    r=scan(v)
    print("%08X -> %d refs %s" % (v,len(r),r[:12]))
