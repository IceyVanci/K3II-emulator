
import sys, json
sys.path.insert(0,".")
from k3ii.engine import cpu as CPUmod
IMG=open("_analysis/p0_image.bin","rb").read()
TEXT_LO,TEXT_HI=0x02000000,0x02A00000
NP=(TEXT_HI-TEXT_LO)>>12
pages=[0]*NP
_orig=CPUmod.Cpu._on_code
def patched(self, uc, address, size, user):
    if TEXT_LO<=address<TEXT_HI:
        pages[(address-TEXT_LO)>>12]+=1
    _orig(self, uc, address, size, user)
CPUmod.Cpu._on_code=patched
c=CPUmod.Cpu(IMG, mode="strict", with_devices=True)
c.timer_enable=True
r=c.run(max_ins=1_200_000_000)
print("ins=%d stop=%s wfi=%d ticks=%d"%(r["instructions"],r["stop_reason"],r["wfi"],r["timer_ticks"]))
exec_pages=[i for i,v in enumerate(pages) if v]
print("executed 4K pages: %d / %d (%.1f%%)"%(len(exec_pages),NP,100.0*len(exec_pages)/NP))
# 64K region summary
import collections
reg=collections.defaultdict(lambda:[0,0])
for i,v in enumerate(pages):
    if not v: continue
    a=TEXT_LO+(i<<12)
    k=a>>16
    reg[k][0]+=1; reg[k][1]+=v
print("")
print("%-10s %6s %14s"%("64K","pages","hits"))
for k in sorted(reg):
    print("0x%05X000 %6d %14d"%(k,reg[k][0],reg[k][1]))
print("")
print("=== never-executed 4K pages (grouped into runs) ===")
runs=[]
i=0
while i<NP:
    if pages[i]==0:
        j=i
        while j<NP and pages[j]==0: j+=1
        runs.append((TEXT_LO+(i<<12),TEXT_LO+(j<<12),j-i))
        i=j
    else: i+=1
print("runs: %d, total pages: %d"%(len(runs),sum(x[2] for x in runs)))
for lo,hi,n in runs:
    if n>=4:
        print("  0x%08X - 0x%08X  %d pages (%.0f KB)"%(lo,hi,n,n*4))
json.dump({"pages":pages,"lo":TEXT_LO},open("_analysis/_bbP_pages.json","w"))
