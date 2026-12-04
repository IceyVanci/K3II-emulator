
"""0x029B64B0 起的 183 个字是什么？看前 20 个。"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
raw=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def u32(a): return int.from_bytes(raw[a-BASE:a-BASE+4],"little")
print("=== 0x029B64B0 起 20 个字 ===")
for i in range(20):
    a=0x029B64B0+i*4
    print("   0x%08X: 0x%08X"%(a,u32(a)))
print("")
print("=== 0x02A4CF2C 起 10 个字 ===")
for i in range(10):
    a=0x02A4CF2C+i*4
    print("   0x%08X: 0x%08X"%(a,u32(a)))
