
"""解码 French UI 文本库：字母 -2，再统计规模与样本。"""
import sys, re, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def dec(d):
    b=bytearray()
    for c in d:
        if 65<=c<=90: b.append((c-65-2)%26+65)
        elif 97<=c<=122: b.append((c-97-2)%26+97)
        else: b.append(c)
    return bytes(b)
# 1) 在 0x02D00000-0x02F00000 区间解码后统计可读串
LO,HI=0x02D00000,0x02F00000
seg=dec(IMG[LO-BASE:HI-BASE])
pat=re.compile(rb"[A-Za-z][A-Za-z0-9 ,.'%/<>=:_()\[\]!?&-]{5,}")
hits=[(LO+m.start(), m.group()) for m in pat.finditer(seg)]
print("解码后可读串（>=6 字符）：%d 条"%len(hits))
print("")
print("=== 样本 40 条 ===")
for a,s in hits[:40]:
    print("   0x%08X  %s"%(a, s.decode('latin1')[:80]))
print("")
# 2) 词频
words=collections.Counter()
for _,s in hits:
    for w in re.findall(rb"[A-Za-z]{3,}", s):
        words[w.lower()]+=1
print("=== 高频词前 30 ===")
for w,n in words.most_common(30):
    print("   %-16s %d"%(w.decode(),n))
