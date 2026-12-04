
"""用固件语种表 + 地址排序，得到准确的语种区间，并重新统计每语种条数。"""
import sys, struct, re, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def u32(a):
    o=a-BASE
    return struct.unpack_from("<I",IMG,o)[0] if 0<=o<=len(IMG)-4 else 0
def sb(c):
    if 65<=c<=90: return (c-65-2)%26+65
    if 97<=c<=122: return (c-97-2)%26+97
    return c
def _ll(b): return (65<=b<=90) or (97<=b<=122)
def dec1(s):
    if not s: return ""
    out=[chr(sb((s[0]+0x20)&0xFF))]
    for c in s[1:]:
        if not _ll(c) and _ll((c+0x20)&0xFF): out.append(chr(sb((c+0x20)&0xFF)))
        else: out.append(chr(sb(c)))
    return "".join(out)
# 收集语种表里所有"看起来是文本指针"的项
ptrs=[]
for k in range(40):
    p=u32(0x02E4B000+4*k)
    if 0x02DD0000<=p<0x02F80000: ptrs.append(p)
ptrs=sorted(set(ptrs))
print("语种表有效指针 %d 个："%len(ptrs))
# 每个指针解出名字（前 6 个可读串里挑一个像语言名的）
names=[]
for p in ptrs:
    cand=[]
    i=p
    for _ in range(30):
        j=IMG.find(b"\x00", i-BASE)
        if j<0 or j<=i-BASE: break
        s=IMG[i-BASE:j]
        if 2<=len(s)<=40:
            t=dec1(s)
            if re.fullmatch(r"[A-Za-z]{4,14}", t): cand.append(t)
            if len(cand)>=3: break
        i=BASE+j+1
    names.append((p, cand[2] if len(cand)>2 else (cand[-1] if cand else "?")))
for p,n in names:
    print("   0x%08X  %s"%(p,n))
print("")
# 用相邻指针的地址差做区间，统计每段条数
tot=0
for idx,(p,nm) in enumerate(names):
    hi = names[idx+1][0] if idx+1<len(names) else p+0x6000
    seg=IMG[p-BASE:hi-BASE]
    cnt=0; i=0
    while i < len(seg):
        j=seg.find(b"\x00", i)
        if j<0: j=len(seg)
        s=seg[i:j]
        if 2<=len(s)<=80:
            t=dec1(s)
            if re.fullmatch(r"[A-Za-z][A-Za-z '()\-\.&/0-9]{1,}", t): cnt+=1
        i=j+1
    tot+=cnt
    print("   %-14s 0x%08X-0x%08X  %4d 条"%(nm,p,hi,cnt))
print("合计 %d 条"%tot)
