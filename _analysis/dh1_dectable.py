
"""找固件自己的 +2 解码表：一个 256 字节表，满足 t['C']='A', t['D']='B', ... t['c']='a'。"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def check(off):
    t=IMG[off:off+256]
    if len(t)<256: return False
    # 期望：大写字母 0x41..0x5A 映射到 (c-2)，小写同理
    ok=0; tot=0
    for src in range(65,91):
        tot+=1
        dst=(src-65+24)%26+65
        if t[src]==dst: ok+=1
    for src in range(97,123):
        tot+=1
        dst=(src-97+24)%26+97
        if t[src]==dst: ok+=1
    return ok>=48
hits=[]
for off in range(0,len(IMG)-256,16):
    if check(off): hits.append(BASE+off)
print("命中 256 字节解码表的地址：%d 处"%len(hits))
for a in hits[:10]:
    print("   0x%08X"%a)
    off=a-BASE
    t=IMG[off:off+256]
    print("      表头 0x00-0x1F:",t[:32].hex(" "))
    print("      'A'..'Z' ->", "".join(chr(t[c]) if 32<=t[c]<127 else "?" for c in range(65,91)))
    print("      'a'..'z' ->", "".join(chr(t[c]) if 32<=t[c]<127 else "?" for c in range(97,123)))
