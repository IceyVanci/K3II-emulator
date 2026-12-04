import numpy as np,sys,collections
sys.stdout.reconfigure(encoding='utf-8',errors='replace')
d=open('_analysis/p0_image.bin','rb').read(); BASE=0x02000000; N=len(d)
w=np.frombuffer(d,dtype='<u4')
def rd32(a):
    o=a-BASE
    return int.from_bytes(d[o:o+4],'little') if 0<=o<=N-4 else None
sites=[]
isl=((w & np.uint32(0x0F1F0000))==np.uint32(0x051F0000))
for i in np.nonzero(isl)[0]:
    i=int(i); x=int(w[i])
    if (x>>22)&1: continue
    s=BASE+i*4; imm=x & 0xFFF
    sites.append((s,(s+8+(imm if (x>>23)&1 else -imm)) & ~3))
val=collections.defaultdict(list)
for (s,sl) in sites:
    v=rd32(sl)
    if v is not None: val[v].append(s)
print('=== 0xFF000000..0xFFFFFFFF 被 LDR 物化的常量 ===')
ts=sorted(v for v in val if 0xFF000000<=v<=0xFFFFFFFF)
print('共 %d 个' % len(ts))
for v in ts:
    print('   0x%08X x%d  %s' % (v,len(val[v]),' '.join('0x%08X'%x for x in sorted(val[v])[:4])))
print()
print('=== 0xFFF6F000 两处出现的上下文 ===')
for a in (0x0202E600,0x02302C6C):
    for k in range(-3,4):
        aa=a+4*k
        print('   0x%08X: 0x%08X%s' % (aa, rd32(aa) or 0, '  <==' if aa==a else ''))
    print()