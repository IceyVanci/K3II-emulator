
import re
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def strings(lo,hi,minlen=4):
    o0=lo-BASE; o1=hi-BASE
    return [(BASE+o0+m.start(), m.group().decode("ascii")) for m in re.finditer(rb"[ -~]{%d,}"%minlen, IMG[o0:o1])]
print("=== 0x02A4E300-0x02A4E600 的字符串 ===")
for a,s in strings(0x02A4E300,0x02A4E600):
    print("   0x%08X  %s"%(a,s))
print("")
print("=== 0x02A79F80-0x02A7A300 的字符串（language 所在表）===")
for a,s in strings(0x02A79F80,0x02A7A300):
    print("   0x%08X  %s"%(a,s[:120]))
