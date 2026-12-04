
import sys, struct, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
def u32(a):
    o=a-BASE
    return struct.unpack_from("<I",IMG,o)[0] if 0<=o<=N-4 else None
# 在字体/图标解码器模块区 0x0277F000-0x027A0000 找指向 rodata(0x02A00000+) 的字面量
cnt=collections.Counter()
sites=collections.defaultdict(list)
for a in range(0x0277F000,0x027A0000,4):
    w=u32(a)
    if w is None: continue
    if (w & 0x0F7F0000)!=0x051F0000: continue
    if ((w>>12)&0xF)==0xF: continue
    if not ((w>>23)&1): continue
    lit=a+8+(w & 0xFFF)
    v=u32(lit)
    if v and 0x02A00000<=v<0x03010000:
        b=v & 0xFFFFF000
        cnt[b]+=1; sites[b].append(lit)
print("=== 0x0277F000-0x027A0000 引用到的 rodata 页（4K 对齐汇总）===")
for b,n in cnt.most_common(20):
    print("   0x%08X  字面量 x%d  sites %s"%(b,n,", ".join("0x%08X"%x for x in sites[b][:4])))
