
import sys, re
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def s(a,maxlen=96):
    o=a-BASE
    seg=IMG[o:o+maxlen]
    e=seg.find(b"\x00")
    if e<0: e=maxlen
    return seg[:e].decode("ascii","replace")
addrs=[0x02A7B344,0x02A7B37C,0x02A7B380,0x02A7B384,0x02A7B396,0x02A7B3A8,
       0x02BB39F2,0x02BB3A04,0x02BB3A18,0x02A5921C,0x02A594A4,0x02A5461C]
for a in addrs:
    raw=IMG[a-BASE:a-BASE+24]
    print("   0x%08X  hex=%s  str=\"%s\""%(a,raw[:12].hex(),s(a)))
print("")
print("=== 0x02A7B320-0x02A7B400 ===")
o0=0x02A7B320-BASE
for m in re.finditer(rb"[ -~]{3,}", IMG[o0:o0+0xE0]):
    print("   0x%08X  %s"%(0x02A7B320+m.start(), m.group().decode("ascii","replace")))
