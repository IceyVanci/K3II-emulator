import sys,time
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
IMG = r'F:\gfx100s-emulator\pentax\_analysis\p0_image.bin'
BASE=0x02000000; data=open(IMG,'rb').read()
md=Cs(CS_ARCH_ARM, CS_MODE_ARM); md.skipdata=True
def sweep(needle, lo=0, hi=None):
    hi = hi or len(data)
    t=time.time(); out=[]; cnt=0
    for i in md.disasm(data[lo:hi], BASE+lo):
        cnt+=1
        if needle in i.op_str:
            out.append((i.address,i.mnemonic,i.op_str))
    print('sweep %s: %d hits from %d insns in %.1fs' % (needle,len(out),cnt,time.time()-t))
    for a,m,o in out[:400]: print('%08X  %-7s %s'%(a,m,o))
if __name__=='__main__':
    sweep(sys.argv[1])
