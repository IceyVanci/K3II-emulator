
"""界面文本库的分页语言分布：每 4 KiB 页解出多少串、样本是什么语言。"""
import sys, re, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def sb(c):
    if 65<=c<=90: return (c-65-2)%26+65
    if 97<=c<=122: return (c-97-2)%26+97
    return c
def dec1(s):
    if not s: return ""
    out=[chr(sb((s[0]+0x20)&0xFF))]
    out += [chr(sb(c)) for c in s[1:]]
    return "".join(out)
LO,HI=0x02DC0000,0x02E60000
seg=IMG[LO-BASE:HI-BASE]
per=collections.defaultdict(lambda: [0,[]])
i=0
while i < len(seg):
    j=seg.find(b"\x00", i)
    if j<0: j=len(seg)
    s=seg[i:j]
    if 3<=len(s)<=60:
        t=dec1(s)
        if re.fullmatch(r"[A-Za-z][A-Za-z '()\-\.&/]{2,}", t):
            a=LO+i
            e=per[a>>12]
            e[0]+=1
            if len(e[1])<3: e[1].append(t)
    i=j+1
print("页基址      串数  样本")
for p_ in sorted(per):
    n,s=per[p_]
    if n>=5:
        print("0x%05X000  %4d  %s"%(p_,n," | ".join(s)))
