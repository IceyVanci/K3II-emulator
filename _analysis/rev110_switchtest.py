
"""0x0247D000-0x0247E000 是 CSwitchTestMode（开关测试模式）的字符串区，看有没有按键名。"""
import sys, re
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
lo,hi = 0x0247C000, 0x0247E800
chunk=IMG[lo-BASE:hi-BASE]
n=0
for part in re.split(rb"[\x00-\x08\x0b-\x1f]", chunk):
    if len(part)>=4 and all(32<=c<127 for c in part):
        try: t=part.decode("ascii")
        except Exception: continue
        print("   %-46s @0x%08X"%(t[:46], 0))  ; n+=1
    if n>=70: break
print("")
print("=== 全部 ASCII 串（带地址）===")
pos=lo
while pos < hi:
    m=re.match(rb"[\x20-\x7e]{4,}", IMG[pos-BASE:hi-BASE])
    if m:
        print("   0x%08X  %s"%(pos, m.group().decode("ascii")[:60]))
        pos += m.end()
    else:
        pos += 1
    if pos > lo + 0x1200: break
