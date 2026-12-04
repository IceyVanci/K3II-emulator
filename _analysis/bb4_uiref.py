
import struct
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
N=len(IMG)
LO,HI=0x02430000,0x02480000
def sext(v,bits):
    if v & (1<<(bits-1)): return v-(1<<bits)
    return v
# ---- 1) literal words pointing into UI range
lit=[]
for o in range(0,N-3):
    v=struct.unpack_from("<I",IMG,o)[0]
    t=v & 0xFFFFFFFE
    if LO<=t<HI:
        lit.append((BASE+o,v))
print("word refs into UI range (any byte alignment): %d"%len(lit))
for a,v in lit[:60]: print("   0x%08X -> 0x%08X"%(a,v))
print("")
# ---- 2) ARM BL/BLX targets into UI range
bl=[]
for o in range(0,N-3,4):
    w=struct.unpack_from("<I",IMG,o)[0]
    cond=w>>28
    if cond==0xF: continue
    # BL: 1011
    if (w>>25)&0x7==0b101:
        imm=sext(w & 0xFFFFFF,24)<<2
        pc=BASE+o+8
        t=pc+imm
        if LO<=t<HI: bl.append((BASE+o,"BL",t))
        # B: 1010
    if (w>>25)&0x7==0b100:
        imm=sext(w & 0xFFFFFF,24)<<2
        pc=BASE+o+8
        t=pc+imm
        if LO<=t<HI: bl.append((BASE+o,"B",t))
print("ARM BL/B targets into UI range: %d"%len(bl))
for a,k,t in bl[:60]: print("   0x%08X %-4s -> 0x%08X"%(a,k,t))
print("")
# ---- 3) reverse: BL from UI range to outside (entry points called FROM ui)
print("--- sample UI region function prologues (push {...,lr})")
