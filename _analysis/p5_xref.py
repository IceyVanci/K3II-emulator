import struct, sys
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM, arm
img = open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000; END=BASE+len(img)
md = Cs(CS_ARCH_ARM, CS_MODE_ARM); md.detail=True
PC = arm.ARM_REG_PC
def w(a): return struct.unpack_from("<I", img, a-BASE)[0]

def xref(target, ctx=14, maxsites=40):
    print("### xref to 0x%08X" % target)
    pools=[]
    for a in range(BASE, END-3, 4):
        if w(a)==target: pools.append(a)
    print("  literal-pool slots: %d %s" % (len(pools), " ".join("%08X"%p for p in pools[:20])))
    sites=[]
    CH=0x10000
    want=set(pools)
    for start in range(BASE, END, CH):
        for i in md.disasm(img[start-BASE:start-BASE+CH], start):
            ops=i.operands
            if i.mnemonic in ("ldr","ldrb","ldrh") and len(ops)==2 and ops[0].type==1 and ops[1].type==3 and ops[1].mem.base==PC:
                t=(i.address+8+ops[1].mem.disp)&0xFFFFFFFF
                if t in want: sites.append(i.address)
    print("  ldr sites: %d %s" % (len(sites), " ".join("%08X"%s for s in sites[:20])))
    for s in sites[:maxsites]:
        print("  --- site 0x%08X ---" % s)
        off=s-ctx*4-BASE
        for i in md.disasm(img[off:off+ctx*4*2], s-ctx*4):
            mark = ">>" if i.address==s else "  "
            print("   %s %08X  %-8s %s" % (mark, i.address, i.mnemonic, i.op_str))
    return pools, sites

if __name__ == "__main__":
    for a in sys.argv[1:]:
        xref(int(a,16)); print()
