import sys, numpy as np
sys.stdout.reconfigure(encoding='utf-8',errors='replace')
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
d=open('_analysis/p0_image.bin','rb').read(); BASE=0x02000000; N=len(d)
w=np.frombuffer(d,dtype='<u4'); md=Cs(CS_ARCH_ARM, CS_MODE_ARM)
def insn(a):
    for i in md.disasm(d[a-BASE:a-BASE+4], a): return i
    return None
def callers(f):
    out=[]
    for i in range(len(w)):
        x=int(w[i]); site=BASE+i*4
        if (x>>24)==0xEB:
            imm=x & 0xFFFFFF
            if imm & 0x800000: imm-=0x1000000
            if site+8+imm*4==f: out.append(site)
    return sorted(out)
cs=callers(0x02026CB0)
print('注册表查找 0x02026CB0 的 BL 调用点 %d 个' % len(cs))
print('  按区段: ' + ' '.join('0x%02Xxxxx:%d'%(c>>16,sum(1 for x in cs if x>>16==c>>16)) for c in sorted(set(x>>16 for x in cs))))
print('  0x0209xxxx 段内的:'); 
for c in cs:
    if (c>>16)==0x0209:
        # 找 id 立即数
        idv=None
        for k in range(1,8):
            i=insn(c-4*k)
            if i is None: break
            if i.op_str.startswith('r1,') and '# in i.op_str' if False else (i.op_str.startswith('r1,') and '#' in i.op_str):
                try: idv=int(i.op_str.split('#')[1].strip(),0)
                except: pass
                break
            if i.mnemonic in ('bl','blx'): break
        print('    站 0x%08X  id=%s' % (c, hex(idv) if idv is not None else '?'))