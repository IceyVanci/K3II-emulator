
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG = open("_analysis/p0_image.bin","rb").read()
B = 0x02000000
def u32(a):
    o=a-B
    return int.from_bytes(IMG[o:o+4],"little") if 0<=o<len(IMG)-4 else None
print("== 复核 d-keysem 的决定性证据：两张表是否逐项相同 ==")
print("A9 表 @0x029DE648, C-Core 表 @0x020BE3F0, 比较 id 0x00..0x2D")
mis = 0
for i in range(0x2E):
    a9 = u32(0x029DE648 + i*2)      # 假设每项 2 字节 (byte,mask)
    cc = u32(0x020BE3F0 + i*2)
    if i < 6 or a9 != cc:
        print("   id 0x%02X: A9 处 0x%08X  C-Core 处 0x%08X %s" % (i, a9 or 0, cc or 0, "" if a9==cc else "  <- 不同"))
    if a9 != cc: mis += 1
print("   不相同的项数: %d / 46" % mis)
print()
print("== 原始字节流对比（前 32 字节）==")
a = IMG[0x029DE648-B:0x029DE648-B+32]
c = IMG[0x020BE3F0-B:0x020BE3F0-B+32]
print("   A9     :", a.hex(" "))
print("   C-Core :", c.hex(" "))
print("   完全一致:", a == c)
