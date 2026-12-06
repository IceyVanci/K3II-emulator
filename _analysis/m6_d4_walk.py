import sys, os, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
img = open(os.path.join(here,'p0_image.bin'),'rb').read()
BASE = 0x02000000
N = len(img) - 4
def w32(a):
    return int.from_bytes(img[a-BASE:a-BASE+4],'little')
def enclosing(a, back=0x2000):
    for off in range(0, back, 4):
        p = a - off
        if p < BASE: break
        w = w32(p)
        if (w & 0xFFFF0000) == 0xE92D0000:
            return p
    return None
CACHE = {}
def callers(target):
    if target in CACHE: return CACHE[target]
    out = []
    for o in range(0, N, 4):
        w = int.from_bytes(img[o:o+4],'little')
        if (w & 0xFF000000) not in (0xEB000000, 0xEA000000): continue
        imm = w & 0xFFFFFF
        if imm & 0x800000: imm -= 0x1000000
        if ((BASE + o + 8) + (imm << 2)) & 0xFFFFFFFF == target: out.append(BASE+o)
    CACHE[target] = out
    return out
def walk(start, depth=8, label='commit'):
    print('--- 从 %s %08X 往上走 ---' % (label, start))
    level = [start]
    for d in range(depth):
        nxt = []
        for f in level:
            cs = callers(f)
            enc = []
            for c in cs:
                e = enclosing(c)
                tgt = e if e else c
                enc.append((c, tgt))
                if tgt not in nxt: nxt.append(tgt)
            print('  L%d %08X <- %d 处 %s' % (d, f, len(cs),
                  ' '.join('%08X(在%s)' % (c, ('%08X'%t) if t else '?') for c, t in enc[:6])))
        if not nxt:
            print('  L%d 顶层：没有静态调用者（可能是任务入口/表驱动）' % (d+1));
            break
        level = nxt[:6]
walk(0x02795764, 7, 'commit 0x02795764')
