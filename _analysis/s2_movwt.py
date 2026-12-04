# -*- coding: utf-8 -*-
"""s2_movwt.py —— 扫 ARM MOVW/MOVT 立即数对，重建 32 位常量，找谁构造 0x40A02B28。"""
import sys, struct, collections, json
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG = open("_analysis/p0_image.bin","rb").read(); BASE=0x02000000
N=len(IMG)//4
words = struct.unpack("<%dI"%N, IMG[:N*4])

recs=[]   # (addr, kind, rd, val16)
for i,w in enumerate(words):
    if (w>>28)!=0xE: continue
    top=(w>>20)&0xFF
    if top not in (0x30,0x34): continue
    if (w>>28)!=0xE: continue
    rd=(w>>12)&0xF; imm=((w>>16)&0xF)<<12 | (w&0xFFF)
    recs.append((i*4+BASE, 'w' if top==0x30 else 't', rd, imm))
print("MOVW/MOVT 站点: %d  (movw=%d movt=%d)"%(
    len(recs), sum(1 for r in recs if r[1]=='w'), sum(1 for r in recs if r[1]=='t')))

# 配对：同 Rd，距离 <= 32 字节
cons=[]  # (movw_addr, movt_addr, value)
by=collections.defaultdict(list)
for a,k,rd,imm in recs: by[rd].append((a,k,imm))
for rd,lst in by.items():
    lst.sort()
    for i,(a,k,imm) in enumerate(lst):
        if k!='w': continue
        for j in range(i+1, len(lst)):
            a2,k2,imm2 = lst[j]
            if a2-a > 64: break
            if k2=='t':
                cons.append((a, a2, (imm2<<16)|imm)); break
print("配对出的 32 位常量: %d"%len(cons))

TARGET=0x40A02B28
exact=[c for c in cons if c[2]==TARGET]
print("\n[命中] 常量 == 0x%08X : %d 处"%(TARGET,len(exact)))
for a,a2,v in exact: print("    movw@0x%08X movt@0x%08X"%(a,a2))

zone=[c for c in cons if 0x40A02000 <= c[2] < 0x40A04000]
print("\n[区间] 常量落在 0x40A02000..0x40A03FFF : %d 处"%len(zone))
for a,a2,v in sorted(zone,key=lambda t:t[0]): print("    0x%08X  (movw@0x%08X)"%(v,a))

# 也看看 0x409F8000.. 区间（TCB 表）
z2=[c for c in cons if 0x409F0000 <= c[2] < 0x40A00000]
print("\n[区间] 常量落在 0x409F0000..0x409FFFFF : %d 处"%len(z2))
for a,a2,v in sorted(z2,key=lambda t:t[0])[:40]: print("    0x%08X  (movw@0x%08X)"%(v,a))

# 全部 RAM 常量按 4KB 页统计，看对象区整体
pg=collections.Counter()
for a,a2,v in cons:
    if 0x40000000<=v<0xC0000000: pg[v>>12]+=1
print("\n[统计] 构造出的 DRAM 常量按 4KB 页(前 25):")
for k,n in pg.most_common(25): print("    0x%08X000 : %d"%(k,n))
json.dump([[a,a2,v] for a,a2,v in cons], open("_analysis/s2_movwt.json","w"))
print("\n已写 _analysis/s2_movwt.json")
