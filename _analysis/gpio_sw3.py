import sys, numpy as np
sys.stdout.reconfigure(encoding='utf-8',errors='replace')
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
d=open('_analysis/p0_image.bin','rb').read(); BASE=0x02000000; N=len(d)
md=Cs(CS_ARCH_ARM, CS_MODE_ARM); w=np.frombuffer(d,dtype='<u4')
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
dis(0x0209C40C,0x0209C560,'CSwitchService 构造 0x0209C40C')
def callers(f):
    out=[]
    for i in range(len(w)):
        x=int(w[i]); site=BASE+i*4
        if (x>>24)==0xEB:
            imm=x & 0xFFFFFF
            if imm & 0x800000: imm-=0x1000000
            if site+8+imm*4==f: out.append(site)
    return sorted(out)
for f in (0x020B95A8,0x020B7B2C,0x02074C38):
    print('0x%08X BL 调用者: %s' % (f,' '.join('0x%08X'%c for c in callers(f)[:10])))