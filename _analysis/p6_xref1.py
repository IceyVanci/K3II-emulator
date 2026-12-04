
import struct
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
END=BASE+len(IMG)
def u32(a): return struct.unpack_from("<I",IMG,a-BASE)[0]
def find_words(targets, lo=BASE, hi=END):
    res={t:[] for t in targets}
    for a in range(lo, hi, 4):
        v=u32(a)
        if v in res: res[v].append(a)
    return res
tg=[0x24C615D,0x24C6174,0x24C6188,0x24C619C,0x24C61B0,0x24C615C,0x24C6160,0x24C6120]
r=find_words(tg)
for t,addrs in r.items():
    print("target %08X -> %d refs: %s"%(t,len(addrs)," ".join("%08X"%x for x in addrs)))
