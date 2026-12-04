
import re,sys
sys.path.insert(0,r"_analysis")
from p6_lib import *
strs=[(m.start()+BASE, m.group().decode('latin1')) for m in re.finditer(rb"[\x20-\x7e]{5,}", IMG)]
for kw in ["display","Display","bright","Bright","Lcd","lcd","Screen","screen"]:
    hits=[(a,s) for a,s in strs if kw in s]
    print("--- %s (%d) ---"%(kw,len(hits)))
    for a,s in hits[:14]:
        print("   %08X %r"%(a,s[:100]))
