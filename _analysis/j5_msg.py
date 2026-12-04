
import sys
sys.path.insert(0,".")
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
a=0x0213A440; n=0xC0
b=IMG[a-BASE:a-BASE+n]
print("=== ASCII 视角 0x%08X ===" % a)
print("".join(chr(x) if 32<=x<127 else "." for x in b))
print()
print("=== 十六进制 ===")
for k in range(0,n,16):
    print("  %08X: %s" % (a+k, " ".join("%02x"%x for x in b[k:k+16])))
print()
# 找这条消息是否以 0 结尾
end=a+b.find(b"\x00")
print("字符串起点附近的 0 结束位置: 0x%08X" % (end if end>a else a))
