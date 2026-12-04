import sys
sys.stdout.reconfigure(encoding='utf-8',errors='replace')
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
d=open('_analysis/p0_image.bin','rb').read(); BASE=0x02000000; N=len(d)
md=Cs(CS_ARCH_ARM, CS_MODE_ARM)
def rd32(a):
    o=a-BASE
    return int.from_bytes(d[o:o+4],'little') if 0<=o<=N-4 else None
def dis(a,b,label):
    print('\n##### %s 0x%08X..0x%08X #####' % (label,a,b))
    for ins in md.disasm(d[a-BASE:b-BASE], a):
        s='  0x%08X  %-6s %-24s' % (ins.address,ins.mnemonic,ins.op_str)
        if '[pc' in ins.op_str and '#' in ins.op_str:
            t=ins.op_str.split('#')[1]; neg=t.startswith('-'); t=t.lstrip('-')
            try: imm=int(t.split(']')[0].strip(),0)
            except: imm=None
            if imm is not None:
                if neg: imm=-imm
                v=rd32(ins.address+8+imm)
                if v is not None: s+='  ; [0x%08X]=0x%08X' % (ins.address+8+imm,v)
        print(s)
dis(0x020B7B2C,0x020B7BE0,'接线 0x020B7B2C（CSwitchService 的唯一接线者）')
dis(0x020B95A8,0x020B9630,'0x020B95A8')
dis(0x02074C38,0x02074CA0,'0x02074C38')