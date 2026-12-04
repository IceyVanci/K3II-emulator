
import sys, collections
sys.path.insert(0,".")
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
cnt=collections.Counter(); sites=collections.defaultdict(list)
for i in range(len(IMG)//4):
    w=int.from_bytes(IMG[i*4:i*4+4],"little")
    if (w & 0x0F000000) == 0x0E000000 and (w & 0x00000F00) == 0x00000F00:
        op1=(w>>21)&7; L=(w>>20)&1; crn=(w>>16)&0xF
        op2=(w>>5)&7; crm=w&0xF
        key=(("MRC" if L else "MCR"), crn, op1, op2, crm)
        cnt[key]+=1
        if len(sites[key])<4: sites[key].append(BASE+i*4)
print("%-4s crn op1 op2 crm  n    sites" % "op")
for k,v in sorted(cnt.items(), key=lambda kv:(-kv[1])):
    print("%-4s c%-2X %d   %d   %-3X %-4d %s" % (k[0],k[1],k[2],k[3],k[4],v,[hex(x) for x in sites[k]]))
print()
print("c13(0xD) 合计:", sum(v for k,v in cnt.items() if k[1]==0xD))
