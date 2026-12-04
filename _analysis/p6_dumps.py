
import re,sys
sys.path.insert(0,r"_analysis")
from p6_lib import *
print("literal @0x2551DD4 =",hex(u32(0x2551DD4)))
print("literal @0x24C6154  =",hex(u32(0x24C6154)), " @0x24C6158 =",hex(u32(0x24C6158)))
print()
strs=[(m.start()+BASE, m.group().decode('latin1')) for m in re.finditer(rb"[\x20-\x7e]{4,}", IMG)]
rx=re.compile(r"####\s*\w+::Dump\(\)")
hits=[(a,s) for a,s in strs if rx.search(s)]
print("Dump() banners:",len(hits))
for a,s in hits: print("   %08X %r"%(a,s[:100]))
