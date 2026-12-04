
import struct,sys
from collections import Counter,defaultdict
sys.path.insert(0,r"_analysis")
from p6_lib import *
def is_dev(v):
    return (0x20000000<=v<0x30000000) or (0x30000000<=v<0x40000000) or (0xC0000000<=v<0xE0000000) or (0xE0000000<=v<0x100000000)
def is_dram(v):
    return 0x40000000<=v<0xC0000000
exact=Counter(); first={}
page=Counter(); pagefirst={}
for a in range(BASE, END-3, 4):
    v=u32(a)
    if is_dev(v) or is_dram(v):
        exact[v]+=1
        if v not in first: first[v]=a
        p=v & ~0xFFF
        page[p]+=1
        if p not in pagefirst: pagefirst[p]=a
print("distinct exact:",len(exact),"distinct pages:",len(page),"total words:",sum(exact.values()))
print("\n=== top 30 device pages (1 KiB) by word count ===")
for p,c in page.most_common(30):
    tag="DEV" if 0xC0000000<=p<0x100000000 or 0x20000000<=p<0x40000000 else "DRAM"
    print("  %08X %-4s count=%-5d first=%08X"%(p,tag,c,pagefirst[p]))
print("\n=== exact values count>=4 (device/DRAM ranges) ===")
for v,c in exact.most_common(200):
    if c>=4:
        tag="DEV " if (0xC0000000<=v<0x100000000 or 0x20000000<=v<0x40000000) else "DRAM"
        print("  %08X %s count=%-4d first=%08X"%(v,tag,c,first[v]))
    else: break
