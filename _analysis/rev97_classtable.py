
"""0x020D0xxx 是一张类描述结构表。把它按 4 字节字 dump 出来，找结构规律。"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def u32(a): return int.from_bytes(IMG[a-BASE:a-BASE+4],"little")
start=0x020D0380
for base in range(start, 0x020D0720, 0x20):
    words=[]
    for i in range(8):
        a=base+i*4
        words.append("%08X"%u32(a))
    # 标注哪一列是指向类名区（0x020D10xx 起）的指针
    marks=""
    for i in range(8):
        v=u32(base+i*4)
        if 0x020D1000 <= v < 0x020D2800: marks += " N"
        elif 0x020A0000 <= v < 0x03000000: marks += " P"
        else: marks += " ."
    print("0x%08X: %s |%s"%(base," ".join(words),marks))
