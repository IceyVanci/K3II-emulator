import sys
sys.stdout.reconfigure(encoding='utf-8',errors='replace')
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
IMG='_analysis/p0_image.bin'; BASE=0x02000000
d=open(IMG,'rb').read(); N=len(d); md=Cs(CS_ARCH_ARM, CS_MODE_ARM)
def rd32(a):
    o=a-BASE
    return int.from_bytes(d[o:o+4],'little') if 0<=o<=N-4 else None
def dis(a,b,label):
    print('\n##### %s 0x%08X..0x%08X #####' % (label,a,b))
    for ins in md.disasm(d[max(0,a-BASE):min(N,b-BASE)], a):
        s='  0x%08X  %-6s %-24s' % (ins.address,ins.mnemonic,ins.op_str)
        if ins.op_str and '[pc' in ins.op_str and '#' in ins.op_str:
            t=ins.op_str.split('#')[1]; neg=t.startswith('-'); t=t.lstrip('-')
            try: imm=int(t.split(']')[0].strip(),0)
            except: imm=None
            if imm is not None:
                if neg: imm=-imm
                v=rd32(ins.address+8+imm)
                if v is not None: s+='  ; [0x%08X]=0x%08X' % (ins.address+8+imm,v)
        print(s)
dis(0x0202D6F0,0x0202D760,'0xFFF6F000 使用点(0x0202D720/2C)')
dis(0x0200B540,0x0200B5A0,'0xFFF64000 使用点(0x0200B55C/574)')
dis(0x02020100,0x02020300,'0xFFF64000/C000/FFFB0000 使用点(boot)')