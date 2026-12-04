
import sys, struct, collections
sys.path.insert(0, ".")
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
def W(a): return struct.unpack_from("<I", img, a-BASE)[0]
i = img.find(b"Root\x00")
print("string 'Root\\0' at 0x%08X" % (BASE+i) if i>=0 else "not found")
for a in (0x022ED664, 0x020D12CF):
    b = img[a-BASE-8:a-BASE+24]
    print("  around 0x%08X: %r" % (a, b))
print()
for v in (0x022ED664,):
    pat = struct.pack("<I", v); j=-1; hits=[]
    while True:
        j = img.find(pat, j+1)
        if j<0: break
        hits.append(BASE+j)
    print("literal %08X count=%d sites=%s" % (v, len(hits), ["%08X"%h for h in hits[:8]]))
# 找所有含 'Root' 的字符串
j=-1; n=0
while True:
    j = img.find(b"Root", j+1)
    if j<0: break
    n+=1
    print("  'Root' @%08X ctx=%r" % (BASE+j, img[j-16:j+24]))
    if n>6: break
