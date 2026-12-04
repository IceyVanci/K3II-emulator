
import struct
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
N=len(IMG)
UI=(0x02430000,0x02480000)
def u32(a):
    o=a-BASE
    if o<0 or o+4>N: return None
    return struct.unpack_from("<I",IMG,o)[0]
# extended runs: allow last word to be end marker; also extend backwards
seeds=[0x029E42D8,0x02A58AF4,0x02A58B28,0x02A590A0,0x02A59E0C,0x02A5ADE8,0x02A5AED4,
       0x02A5B9D8,0x02A5C188,0x02A5C364,0x02A5C378,0x02A5CAD4,0x02A5CDB8,0x02A5CDEC,
       0x02A5E670,0x02A5E818,0x02A5EA88,0x02A5F34C,0x02A5FC2C,0x02A5FE24]
# recompute all runs properly
runs=[]
i=0
while i < N-12:
    j=i; cnt=0
    while j+4<=N:
        v=struct.unpack_from("<I",IMG,j)[0]
        if UI[0]<=(v&~1)<UI[1]: cnt+=1; j+=4
        else: break
    if cnt>=3: runs.append((BASE+i,cnt)); i=j
    else: i+=4
print("UI vtables: %d"%len(runs))
# extend each run to include the type_info word before it if it points to .data/rodata
print("%-12s %3s  entries"%("vtable","n"))
refs={}
for a,c in runs:
    ents=[u32(a+k*4) for k in range(c)]
    print("0x%08X %3d  %s"%(a,c," ".join("0x%08X"%e for e in ents)))
    refs[a]=ents
print("")
# find literal refs (4-aligned words) to each vtable address
allref={}
for a in refs:
    needle=struct.pack("<I",a)
    i=0; hits=[]
    while True:
        j=IMG.find(needle,i)
        if j<0: break
        if j%4==0: hits.append(BASE+j)
        i=j+1
    allref[a]=hits
print("--- literal refs to each UI vtable ---")
for a,ents in refs.items():
    h=allref[a]
    print("0x%08X  %d refs: %s"%(a,len(h),", ".join("0x%08X"%x for x in h[:8])))
