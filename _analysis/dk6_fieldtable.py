
"""dk6: 转储 A9 侧字段表 0x029DE648（Item*8: u32 byte, u8 mask, u8 shift?），与 C-Core 表 0x020BE3F0 对照。"""
import sys, os, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
BASE = 0x02000000
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, "p0_image.bin"), "rb").read()
def rd32(a):
    o = a - BASE
    return struct.unpack_from("<I", data, o)[0] if 0 <= o <= len(data)-4 else None
def rd8(a):
    o = a - BASE
    return data[o] if 0 <= o < len(data) else None

CORETAB = 0x020BE3F0
print("item  --- C-Core 0x020BE3F0 ---   --- A9 0x029DE648 ---")
print("      group mask                  byte mask shift")
for i in range(0x40):
    cg = rd32(CORETAB + 8*i); cm = rd32(CORETAB + 8*i + 4)
    ab = rd32(0x029DE648 + 8*i); am = rd8(0x029DE648 + 8*i + 4); ash = rd8(0x029DE648 + 8*i + 5)
    flag = ""
    if cg is not None and ab is not None and cg == ab and (cm & 0xFF) == am:
        flag = "  SAME"
    print("%02X    %-2s 0x%02X                  %-2d 0x%02X    %d%s" % (
        i, cg, (cm or 0) & 0xFF, ab, am, ash, flag))
print()
print("=== 表 0x029DE648 尾部（item 0x36..0x3F）原始 ===")
for i in range(0x30, 0x40):
    a = 0x029DE648 + 8*i
    print("%02X @%08X  %08X %08X  %s" % (i, a, rd32(a) or 0, rd32(a+4) or 0,
        " ".join("%02X" % (rd8(a+k) or 0) for k in range(8))))
