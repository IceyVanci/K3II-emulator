import struct, sys
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
IMG = r'F:\gfx100s-emulator\pentax\_analysis\p0_image.bin'
BASE=0x02000000
data=open(IMG,'rb').read()
md=Cs(CS_ARCH_ARM, CS_MODE_ARM); md.detail=False
def target_of_bl(w, addr):
    if (w >> 24) == 0xEB:
        imm = w & 0xFFFFFF
        if imm & 0x800000: imm -= 0x1000000
        return (addr + 8 + (imm<<2)) & 0xFFFFFFFF
    return None
def callers(t):
    out=[]
    n=len(data)
    for off in range(0, n-4, 4):
        w=struct.unpack_from('<I',data,off)[0]
        if (w>>24)==0xEB:
            tt=target_of_bl(w, BASE+off)
            if tt==t: out.append(BASE+off)
    return out
def win(a, before=0x40, after=0x10):
    s=a-before; e=a+after
    code=data[s-BASE:e-BASE]
    for i in md.disasm(code, s):
        print('%08X  %-8s %s' % (i.address, i.mnemonic, i.op_str))
if __name__=='__main__':
    for a in sys.argv[1:]:
        t=int(a,16); cs=callers(t)
        print('=== callers of %08X: %d' % (t,len(cs)))
        for c in cs: print('  %08X'%c)
