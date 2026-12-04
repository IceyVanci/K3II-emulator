
import sys
sys.path.insert(0, ".")
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
N = len(img)
W = [int.from_bytes(img[o:o+4], "little") for o in range(0, N - 4, 4)]
ADR = [BASE + o for o in range(0, N - 4, 4)]

def movw(rd, imm16):
    return 0xE3000000 | (((imm16 >> 12) & 0xF) << 16) | ((rd & 0xF) << 12) | (imm16 & 0xFFF)

def movt(rd, imm16):
    return 0xE3400000 | (((imm16 >> 12) & 0xF) << 16) | ((rd & 0xF) << 12) | (imm16 & 0xFFF)

def find_pair(lo, hi):
    hits = []
    for rd in range(16):
        wlo, whi = movw(rd, lo), movt(rd, hi)
        for i, w in enumerate(W):
            if w != wlo:
                continue
            for j in range(i + 1, min(i + 6, len(W))):
                if W[j] == whi:
                    hits.append((ADR[i], ADR[j], rd))
                    break
            for j in range(max(0, i - 5), i):
                if W[j] == whi:
                    hits.append((ADR[j], ADR[i], rd))
                    break
    return hits

for tgt in (0x0266A53C, 0x026C2C8C, 0x026C2550):
    hits = find_pair(tgt & 0xFFFF, (tgt >> 16) & 0xFFFF)
    print("0x%08X  movw/movt pairs: %s" % (tgt, [(hex(a), hex(b), "r%d" % r) for a, b, r in hits][:10]))
