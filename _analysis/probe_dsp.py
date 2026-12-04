
import sys
sys.path.insert(0, ".")
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
for s in (b"DSP", b"Dsp", b"DspCore", b"DSP_", b"dsp"):
    i=-1; hits=[]
    while True:
        i = img.find(s, i+1)
        if i<0: break
        hits.append(BASE+i)
    print("%-10r %4d  %s" % (s, len(hits), ["%08X"%h for h in hits[:10]]))
print()
# 看 0x0273D120 附近（DSP 异常状态块的池）
import struct
def W(a): return struct.unpack_from("<I", img, a-BASE)[0]
print("=== 0x0273D100 .. 0x0273D1A0 ===")
for a in range(0x0273D100, 0x0273D1A0, 4):
    w = W(a)
    tag = ""
    if 0x30000000 <= w < 0x31000000: tag=" <0x3xxxxxxx>"
    elif 0xF0000000 <= w < 0xFFFFFFFF: tag=" <mmio>"
    elif 0x40000000 <= w < 0xC0000000: tag=" <ram>"
    print("  %08X = %08X%s" % (a, w, tag))
