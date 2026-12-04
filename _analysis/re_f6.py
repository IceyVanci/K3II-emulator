
import json, collections, bisect, array
from capstone import *
from capstone.arm import *
IMG=open('_analysis/p0_image.bin','rb').read(); BASE=0x02000000; LEN=len(IMG)
arr=array.array('I'); arr.frombytes(IMG[:LEN//4*4]); n=len(arr)
md=Cs(CS_ARCH_ARM,CS_MODE_ARM); md.detail=True
def w32(va):
    o=va-BASE
    return int.from_bytes(IMG[o:o+4],'little') if 0<=o<=LEN-4 else None
bl_index=collections.defaultdict(list)
for i in range(n):
    w=arr[i]
    if (w>>24)==0xEB:
        imm=w&0xFFFFFF
        if imm&0x800000: imm-=0x1000000
        s=BASE+i*4; t=s+8+(imm<<2)
        if BASE<=t<BASE+LEN: bl_index[t].append(s)
G=json.load(open('_analysis/re_f5_groups.json',encoding='utf-8'))
entries=[int(k,16) for k in G]
print("groups",len(entries))
havec=[e for e in entries if bl_index.get(e)]
print("groups with direct-BL callers",len(havec),"of",len(entries))
allc=set()
for e in entries:
    for s in bl_index.get(e,[]): allc.add(s)
print("total call sites to getters",len(allc))
# which getter has most callers
for e in sorted(havec,key=lambda e:-len(bl_index[e]))[:15]:
    print("  getter %08X callers=%d  regs=%s"%(e,len(bl_index[e]),[hex(a) for a in G[hex(e)]["addrs"]][:4]))
# sanity: known functions
for f in (0x026743B0,0x02673390,0x02662C04):
    print("  fn %08X callers=%s"%(f,[hex(s) for s in bl_index.get(f,[])][:6]))
