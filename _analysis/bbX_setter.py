
import struct
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
# movw rX, #0xD258  -> (w>>20)&0xFF == 0x30 and imm16 == 0xD258
hits=[]
for o in range(0,N-3,4):
    w=struct.unpack_from("<I",IMG,o)[0]
    if (w>>20)&0xFF != 0x30: continue
    imm=((w>>16)&0xF)<<12 | (w&0xFFF)
    if imm==0xD258:
        hits.append(BASE+o)
print("movw #0xD258 sites: %d  %s"%(len(hits),", ".join("0x%08X"%h for h in hits[:10])))
# strb rX,[rY,#0x258]
hits2=[]
for i in md.disasm(bytes(IMG),BASE):
    if i.mnemonic in ("strb","str") and ", #0x258]" in i.op_str:
        hits2.append((i.address,i.mnemonic,i.op_str))
print("str/strb ...#0x258] sites: %d"%len(hits2))
for a,m,o in hits2[:20]: print("   0x%08X %s %s"%(a,m,o))
