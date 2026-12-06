import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
img = open(os.path.join(here,'p0_image.bin'),'rb').read()
BASE = 0x02000000
def w32(a):
    o = a - BASE; return int.from_bytes(img[o:o+4],'little')
def enclosing(a, back=0x2000):
    for off in range(0, back, 4):
        p = a - off
        if p < BASE: break
        w = w32(p)
        if (w & 0xFFFF0000) == 0xE92D0000:
            return p
    return None
targets = [0x02752430, 0x02752474, 0x02752488]
seen = []
for t in targets:
    f = enclosing(t)
    print('%08X 所在函数起 %s' % (t, ('%08X' % f) if f else '?'))
    if f and f not in seen: seen.append(f)
def callers(target):
    out = []
    for o in range(0, len(img)-4, 4):
        w = int.from_bytes(img[o:o+4],'little')
        if (w & 0xFF000000) not in (0xEB000000, 0xEA000000): continue
        imm = w & 0xFFFFFF
        if imm & 0x800000: imm -= 0x1000000
        if ((BASE + o + 8) + (imm << 2)) & 0xFFFFFFFF == target: out.append(BASE+o)
    return out
print()
for f in seen:
    cs = callers(f)
    print('进入 %08X：%d 处 %s' % (f, len(cs), ' '.join('%08X'%c for c in cs[:10])))
    for c in cs[:6]:
        g = enclosing(c)
        print('    %08X 在函数 %s 内' % (c, ('%08X'%g) if g else '?'))
