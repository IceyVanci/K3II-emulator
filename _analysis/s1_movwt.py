# -*- coding: utf-8 -*-
"""s1_movwt: recover 32-bit constants materialised with MOVW/MOVT pairs, index by value."""
import struct, sys, json, os
IMG = "_analysis/p0_image.bin"; BASE = 0x02000000
data = open(IMG, "rb").read(); N = len(data)
CACHE = "_analysis/s1_movwt.json"

def build():
    n = N // 4
    words = struct.unpack_from("<%dI" % n, data, 0)
    movw = {}   # rd -> list of (idx, imm)
    pairs = {}  # value -> [code_addr]
    for k, w in enumerate(words):
        if (w & 0xFFF00000) == 0xE3000000 or (w & 0xFF7F0000) == 0xE3000000:
            rd = (w >> 12) & 0xF
            imm = ((w >> 16) & 0xF) << 12 | (w & 0xFFF)
            movw.setdefault(rd, []).append((k, imm))
    for rd, lst in movw.items():
        for (i, imm) in lst:
            lo = imm
            for j in range(i + 1, min(i + 8, n)):
                w2 = words[j]
                if (w2 & 0xFFF00000) != 0xE3400000:
                    continue
                if ((w2 >> 12) & 0xF) != rd:
                    continue
                hi = ((w2 >> 16) & 0xF) << 12 | (w2 & 0xFFF)
                val = (hi << 16) | lo
                pairs.setdefault(val, []).append(BASE + i * 4)
                break
    return {("%08X" % k): v for k, v in pairs.items()}

def load():
    if os.path.exists(CACHE):
        d = json.load(open(CACHE))
    else:
        d = build(); json.dump(d, open(CACHE, "w"))
    return {int(k, 16): v for k, v in d.items()}

if __name__ == "__main__":
    p = load()
    print("distinct 32-bit constants:", len(p))
    for s in sys.argv[1:]:
        a = int(s, 0)
        print("0x%08X materialised at: %s" % (a, ["0x%08X" % x for x in p.get(a, [])]))
