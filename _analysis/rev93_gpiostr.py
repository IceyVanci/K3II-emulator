
"""挖 GPIO 与 IZA 相关的寄存器全名字符串——这是建模按键/传感器的直接依据。"""
import sys, re, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000

def strings_from(needle, limit=60, span=0x400):
    i=IMG.find(needle.encode())
    if i<0:
        print("未找到", needle); return
    print("=== %s 起始 0x%08X ==="%(needle, BASE+i))
    chunk=IMG[i:i+span*8]
    n=0
    for part in re.split(rb"[\x00-\x08\x0b-\x1f]", chunk):
        if len(part)>=5 and all(32<=c<127 for c in part):
            print("   ", part.decode("ascii")[:80]); n+=1
            if n>=limit: break
    print("")

strings_from("GPIO", 50, 0x200)
print("")
strings_from("IO_SendCommand", 20, 0x100)
