
"""提取镜像里的界面文本库（+2 移位），输出成可读文件。"""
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
# 扫描 0x02D80000-0x02E80000，按 \0 切串，解码后保留"看起来像界面文本"的
LO,HI=0x02D80000,0x02E80000
seg=IMG[LO-BASE:HI-BASE]
D=dec(seg)
out=[]
for m in re.finditer(rb"[\x20-\x7e]{4,120}", D):
    s=m.group()
    # 至少一半是字母，且含空格或长度>=6
    letters=sum(1 for c in s if 65<=c<=90 or 97<=c<=122)
    if letters < len(s)*0.6: continue
    t=s.decode('latin1')
    if not re.search(r"[A-Za-z]{3}", t): continue
    out.append((LO+m.start(), t))
print("候选界面串：%d 条"%len(out))
with open("_analysis/ui_text_decoded.txt","w",encoding="utf-8") as f:
    f.write("# PENTAX K-3 II 界面文本库（原始字节为 +2 字母移位，此处已 -2 解码）\n")
    f.write("# 地址 = 镜像内绝对地址（镜像基址 0x02000000）\n\n")
    for a,t in out:
        f.write("0x%08X  %s\n"%(a,t))
print("已写 _analysis/ui_text_decoded.txt")
print("")
print("=== 前 50 条 ===")
for a,t in out[:50]:
    print("   0x%08X  %s"%(a,t[:90]))
