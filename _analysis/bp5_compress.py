
"""数据区是否有压缩块？按 64KB 块算字节熵 + 扫常见压缩/资源魔数。"""
import math, struct, collections
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def entropy(b):
    if not b: return 0.0
    c=collections.Counter(b)
    n=len(b)
    return -sum((v/n)*math.log2(v/n) for v in c.values())
print("=== 按 64KB 块的熵（只在 >=7.5 时才可能是压缩/加密）===")
lo,hi=0x02000000,0x0300F000
for a in range(lo,hi,0x10000):
    o=a-BASE
    h=entropy(IMG[o:o+0x10000])
    if h>=7.5:
        print("   0x%08X  H=%.2f"%(a,h))
print("")
print("=== 常见魔数扫描 ===")
magics={b"\x78\x9C":"zlib",b"\x78\x01":"zlib(lo)",b"\x1F\x8B":"gzip",b"\x04\x22\x4D\x18":"lz4",
        b"\x28\xB5\x2F\xFD":"zstd",b"\x5D\x00\x00":"lzma",b"\x89PNG":"png",b"\xFF\xD8\xFF":"jpeg",
        b"BZh":"bzip2"}
for m,name in magics.items():
    hits=[]; i=0
    while True:
        j=IMG.find(m,i)
        if j<0: break
        hits.append(BASE+j); i=j+1
    print("   %-10s %d 处 %s"%(name,len(hits),", ".join("0x%08X"%h for h in hits[:5])))
print("")
print("=== 全镜像 ASCII 字符串统计 ===")
import re
ss=re.findall(rb"[ -~]{8,}",IMG)
print("   len>=8 可打印串: %d 条，总字节 %d"%(len(ss),sum(len(x) for x in ss)))
print("   占镜像比例: %.2f%%"%(100.0*sum(len(x) for x in ss)/len(IMG)))
