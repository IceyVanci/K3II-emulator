
"""只提取真正的界面文本区（0x02DE0000-0x02E20000），并做更好的过滤。"""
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
LO,HI=0x02DE0000,0x02E20000
D=dec(IMG[LO-BASE:HI-BASE])
# 以 \0 切分，取长度>=4 且全为可打印的段
out=[]
i=0
while i < len(D):
    j=D.find(b"\x00", i)
    if j<0: j=len(D)
    s=D[i:j]
    if 4<=len(s)<=120 and all(32<=c<127 or c in (0x0a,0x0b,0x0c,0x0d) for c in s):
        t=s.decode('latin1')
        if re.search(r"[A-Za-z]{3}", t):
            out.append((LO+i, t))
    i=j+1
print("界面文本串：%d 条"%len(out))
with open("_analysis/ui_strings_de.txt","w",encoding="utf-8") as f:
    f.write("# PENTAX K-3 II 界面文本（0x02DE0000-0x02E20000，原始为 +2 字母移位，此处 -2 解码）\n\n")
    for a,t in out:
        f.write("0x%08X  %s\n"%(a,t))
print("已写 _analysis/ui_strings_de.txt")
print("")
print("=== 前 60 条 ===")
for a,t in out[:60]:
    print("   0x%08X  %s"%(a,t[:80]))
print("")
print("=== 其中含空格的多词条目（真正的句子/标签），取 40 条 ===")
n=0
for a,t in out:
    if " " in t.strip() and len(t)>8:
        print("   0x%08X  %s"%(a,t[:80])); n+=1
        if n>=40: break
