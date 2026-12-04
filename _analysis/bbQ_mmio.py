
import struct, collections
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
N=len(IMG)
def dev(v):
    if v is None: return False
    return ((0xC0000000<=v<0xE0000000) or (0x20000000<=v<0x21000000) or
            (0x30000000<=v<0x31000000) or (0xF8000000<=v<0xFFFF0000) or
            (0xCF000000<=v<0xCF010000))
def scan(lo,hi):
    md=Cs(CS_ARCH_ARM,CS_MODE_ARM); md.detail=True
    found=collections.Counter()
    for ins in md.disasm(bytes(IMG[lo-BASE:hi-BASE]),lo):
        if "pc" in ins.op_str and ins.mnemonic in ("ldr","add","sub","mov"):
            # literal load: ldr rX,[pc,#imm]
            if ins.mnemonic=="ldr" and "[pc" in ins.op_str:
                import re
                m=re.search(r"#(0x[0-9a-fA-F]+|\d+)",ins.op_str)
                if m:
                    d=int(m.group(1),16) if m.group(1).startswith("0x") else int(m.group(1))
                    tgt=ins.address+8+d
                    o=tgt-BASE
                    if 0<=o<=N-4:
                        v=struct.unpack_from("<I",IMG,o)[0]
                        if dev(v): found[v]+=1
    return found
for name,lo,hi in [("display 0x02710000-0x02720000",0x02710000,0x02720000),
                   ("ui 0x02430000-0x02480000",0x02430000,0x02480000),
                   ("0x02660000-0x02680000 LVS",0x02660000,0x02680000)]:
    f=scan(lo,hi)
    print("=== %s : %d distinct device literals"%(name,len(f)))
    for v,c in f.most_common(40):
        print("    0x%08X  x%d"%(v,c))
    print("")
