
"""找出镜像里所有引用 0x4041E8xx 这块对象的字面量，看谁在用它（找注册函数）。"""
import struct, collections
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
def img32(a):
    o=a-BASE
    return struct.unpack_from("<I",IMG,o)[0] if 0<=o<=N-4 else None
LO,HI=0x4041E800,0x4041E8C0
hits=collections.defaultdict(list)
for o in range(0,N-3,4):
    v=struct.unpack_from("<I",IMG,o)[0]
    if LO<=v<HI: hits[v].append(BASE+o)
print("引用该对象的字面量：%d 个不同值"%len(hits))
for v in sorted(hits):
    ss=hits[v]
    print("   0x%08X  x%-2d  sites %s"%(v,len(ss),", ".join("0x%08X"%s for s in ss[:6])))
