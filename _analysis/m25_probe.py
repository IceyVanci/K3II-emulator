import sys, os
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import sys, time, array, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
t0=time.time()
try:
    import numpy as np
    print("numpy OK", np.__version__)
except Exception as e:
    print("numpy FAIL", e)
data=open(r"F:\gfx100s-emulator\pentax\_analysis\p0_image.bin","rb").read()
print("img", len(data), hex(len(data)+0x02000000))
BASE=0x02000000
w=array.array("I"); w.frombytes(data)
print("words", len(w), "load %.2fs"%(time.time()-t0))
t0=time.time()
n=0
for i in range(len(w)):
    x=w[i]
    if (x>>28)!=0xF and ((x>>24)&0xF)==0xB:
        n+=1
print("BL count", n, "%.2fs"%(time.time()-t0))
# prologue count
t0=time.time()
p=0
for x in w:
    if (x & 0x0FFF4000)==0x092D4000:
        p+=1
print("push{lr} count", p, "%.2fs"%(time.time()-t0))
