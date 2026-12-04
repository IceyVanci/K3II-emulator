
import sys, struct
sys.path.insert(0,".")
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def refs(addr, limit=10):
    lit=struct.pack("<I",addr); out=[]; i=IMG.find(lit)
    while i>=0 and len(out)<limit:
        out.append(BASE+i); i=IMG.find(lit,i+1)
    return out
for a in (0x02A57880,0x02A57884,0x02A57888,0x02A578A8,0x02A578B4,0x02A578BA,0x02A57850):
    print("0x%08X 被引用: %s" % (a, [hex(x) for x in refs(a)]))
print()
# 找 "EMLock" 前后的字符串
o=0x02A578A8-BASE
blob=IMG[o-0x10:o+0x40]
print("字符串区:", blob.hex())
print("可打印:", "".join(chr(x) if 32<=x<127 else "." for x in blob))
