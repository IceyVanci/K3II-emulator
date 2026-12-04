# -*- coding: utf-8 -*-
"""Find pointer tables: runs of >=4 consecutive code pointers, and locate our functions in them."""
import struct
BASE=0x02000000
img=open("_analysis/p0_image.bin","rb").read(); N=len(img)
LO, HI = BASE, BASE+N
words=struct.unpack_from("<%dI"%(N//4), img, 0)

def isptr(w):
    return LO <= w < HI and (w & 1) == 0

runs=[]
i=0
n=len(words)
while i<n:
    if isptr(words[i]):
        j=i
        while j<n and isptr(words[j]): j+=1
        if j-i>=4: runs.append((BASE+i*4, j-i))
        i=j
    else:
        i+=1
print("pointer-table runs (>=4 words):", len(runs))
runs.sort(key=lambda t:-t[1])
print("largest 12:")
for a,c in runs[:12]:
    print("   %08X  %d words  first=%08X last=%08X" % (a,c,words[(a-BASE)//4],words[(a-BASE)//4+c-1]))

TARGETS=[0x023001A0,0x02301D3C,0x02303D50,0x02308FC4,0x024BA808,0x02513A40,0x02518498,
         0x02519A04,0x0251F7C0,0x02524A90,0x02526A64,0x025551E4,0x0258C5BC,0x0258E9D0,
         0x02594978,0x025A1078,0x025A5AA4,0x026305B0,0x02662C04,0x026C07CC,0x026DB570,
         0x026E20B4,0x026EFEBC,0x026FEAEC,0x026FF700,0x0270DED0,0x02737DE4,0x0273EFB8,
         0x02742AB8,0x02787F18,0x02792528,0x027DA608,0x02814EA0,0x0281E6C0,0x02822090,
         0x02703F98,0x02704028,0x02704038,0x02704044]
print()
print("== .word references for the thunk's callers ==")
for t in TARGETS:
    b=struct.pack("<I",t); hits=[]; k=img.find(b)
    while k>=0:
        hits.append(k); k=img.find(b,k+1)
    lab=[]
    for h in hits:
        # which run does it belong to?
        rr=[r for r in runs if r[0]<=BASE+h<r[0]+4*r[1]]
        lab.append("%08X%s"%(BASE+h, ("(run@%08X len%d idx%d)"%(rr[0][0],rr[0][1],(BASE+h-rr[0][0])//4)) if rr else ""))
    print("  %08X  refs=%d  %s" % (t,len(hits),", ".join(lab[:6])))
