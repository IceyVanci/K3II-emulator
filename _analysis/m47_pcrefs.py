import sys,re,time
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
IMG = r'F:\gfx100s-emulator\pentax\_analysis\p0_image.bin'
BASE=0x02000000; data=open(IMG,'rb').read()
md=Cs(CS_ARCH_ARM, CS_MODE_ARM); md.skipdata=True
def pc_refs(target):
    out=[]
    for i in md.disasm(data, BASE):
        if 'pc' not in i.op_str: continue
        m=re.search(r'#(-?0x[0-9a-fA-F]+)', i.op_str)
        if not m: continue
        v=int(m.group(1),16)
        mn=i.mnemonic
        calc=None
        if mn.startswith('add'): calc=(i.address+8+v) & 0xFFFFFFFF
        elif mn.startswith('sub'): calc=(i.address+8-v) & 0xFFFFFFFF
        elif mn.startswith('ldr'): calc=(i.address+8+v) & 0xFFFFFFFF
        if calc==target: out.append((i.address,i.mnemonic,i.op_str))
    return out
if __name__=='__main__':
    for a in sys.argv[1:]:
        t=int(a,16); r=pc_refs(t)
        print('=== pc-refs to %08X: %d'%(t,len(r)))
        for x in r[:50]: print('  %08X  %s %s'%x)
