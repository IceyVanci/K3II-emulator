
import struct
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
N=len(IMG)
TEXT=(0x02000200,0x02A00000)
UI=(0x02430000,0x02480000)
def u32(a):
    o=a-BASE
    if o<0 or o+4>N: return None
    return struct.unpack_from("<I",IMG,o)[0]
# 1) find all "task descriptor"-like structs: word at +8 is a code pointer
cands=[]
for a in range(BASE, BASE+N-0x40, 4):
    m=u32(a+8)
    if m is None: continue
    t=m & ~1
    if TEXT[0]<=t<TEXT[1]:
        cands.append((a,m))
print("structs with word[+8] = code pointer: %d"%len(cands))
known={0x02A58FD0,0x02A77A08,0x02A775CC,0x02A5C5C8,0x02A64544,0x02A59D24,0x02A68AB4,0x02A63550}
print("")
print("--- do any have +8 inside UI region? ---")
hits=[(a,m) for a,m in cands if UI[0]<= (m&~1) <UI[1]]
print("count=%d"%len(hits))
for a,m in hits[:30]:
    print("   struct@0x%08X  word = 0x%08X"%(a,m))
print("")
print("--- sample known task descriptor 0x02A68AB4 (slot66) layout ---")
for i in range(0,0x40,4):
    v=u32(0x02A68AB4+i)
    print("   +0x%02X = 0x%08X"%(i,v))
print("")
# 2) vtables in .data whose entries land in UI region: runs of >=3 aligned words
print("--- word runs (>=3) fully inside UI region, anywhere in image ---")
i=0
runs=[]
while i < N-12:
    ok=True
    j=i
    cnt=0
    while j+4<=N:
        v=struct.unpack_from("<I",IMG,j)[0]
        if UI[0]<=(v&~1)<UI[1]:
            cnt+=1; j+=4
        else: break
    if cnt>=3: runs.append((BASE+i,cnt))
    i = j if cnt>=3 else i+4
print("runs=%d"%len(runs))
for a,c in runs[:20]: print("   0x%08X  %d words"%(a,c))
