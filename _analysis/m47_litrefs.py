import sys, re, struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
IMG=r'F:\gfx100s-emulator\pentax\_analysis\p0_image.bin'; BASE=0x02000000
d=open(IMG,'rb').read()
md=Cs(CS_ARCH_ARM, CS_MODE_ARM)
s=int(sys.argv[1],16); e=int(sys.argv[2],16)
for i in md.disasm(d[s-BASE:e-BASE], s):
    m=re.search(r'\[pc, #(-?0x[0-9a-f]+)\]', i.op_str)
    if m:
        a=i.address+8+int(m.group(1),16)
        if a<BASE or a+4>BASE+len(d): continue
        v=struct.unpack_from('<I', d, a-BASE)[0]
        st=''
        if BASE<=v<BASE+len(d):
            bb=d[v-BASE:v-BASE+80].split(b'\0')[0]
            st=repr(bb[:70])
        print('%08X  %s %s -> @%08X = %08X %s'%(i.address,i.mnemonic,i.op_str,a,v,st))
