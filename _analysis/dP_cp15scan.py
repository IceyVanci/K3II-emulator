
import sys, collections
sys.path.insert(0,".")
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
cnt=collections.Counter()
sites=collections.defaultdict(list)
n=len(IMG)//4
for i in range(n):
    w=int.from_bytes(IMG[i*4:i*4+4],"little")
    if (w & 0x0F000000) == 0x0E000000 and (w & 0x00000F00) == 0x00000F00:
        # CDP/MCR/MRC with coproc 1111
        op1=(w>>21)&7; L=(w>>20)&1; crn=(w>>16)&0xF; rt=(w>>12)&0xF
        op2=(w>>5)&7; crm=w&0xF
        if crn==0 and op1==0 and crm==0 and op2 in (0,1,2,3,4,5):
            key=("MR"+("C" if L else "R"), crn, op2, crm)
            cnt[key]+=1
            if len(sites[key])<3: sites[key].append(BASE+i*4)
for k,v in sorted(cnt.items(), key=lambda kv:-kv[1]):
    print("%-6s crn=c%X opc2=%d crm=%X  x%-4d  %s" % (k[0],k[1],k[2],k[3],v,[hex(x) for x in sites[k]]))
print()
# 只统计 c13
print("c13 相关合计:", sum(v for k,v in cnt.items() if k[1]==0xD))
