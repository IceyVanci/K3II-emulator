import struct, sys, re
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
IMG = r'F:\gfx100s-emulator\pentax\_analysis\p0_image.bin'
BASE=0x02000000; data=open(IMG,'rb').read()
md=Cs(CS_ARCH_ARM, CS_MODE_ARM)
def dis(s,e):
    return list(md.disasm(data[s-BASE:e-BASE], s))
if __name__=='__main__':
    csf=[int(x,16) for x in sys.argv[1:]]
    for c in csf:
        ins=list(dis(c-0x100,c+4))
        # keep instructions whose address within 0x100 before and print those writing r1
        hits=[]
        for i in ins:
            if re.match(r'r1,', i.op_str) and i.mnemonic in ('mov','movs','mvn','ldr','add','sub','orr','and','bic'):
                hits.append('%08X %s %s'%(i.address,i.mnemonic,i.op_str))
        print('%08X: %s' % (c, ' || '.join(hits[-4:])))
