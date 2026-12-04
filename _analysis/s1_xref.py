# -*- coding: utf-8 -*-
"""s1_xref: build ARM BL call map + word xrefs over the whole image; query by address."""
import struct, sys, json, os
IMG = "_analysis/p0_image.bin"; BASE = 0x02000000
data = open(IMG, "rb").read(); N = len(data)
CACHE = "_analysis/s1_callmap.json"

def build():
    bl = {}   # target -> [sites]
    wref = {}
    # BL/B with cond, ARM 32-bit
    n = N // 4
    words = struct.unpack_from("<%dI" % n, data, 0)
    for k in range(n):
        w = words[k]
        a = BASE + k*4
        # branch: bits 27-25 == 101
        if (w & 0x0E000000) == 0x0A000000:
            off = w & 0x00FFFFFF
            if off & 0x00800000: off -= 0x01000000
            tgt = a + 8 + (off << 2)
            if BASE <= tgt < BASE + N:
                bl.setdefault(tgt, []).append(a)
        # word pointer into image
        if BASE <= w < BASE + N:
            wref.setdefault(w, []).append(a)
    return {"bl": {("%08X"%k): v for k, v in bl.items()},
            "wref": {("%08X"%k): v for k, v in wref.items()}}

def load():
    if os.path.exists(CACHE):
        d = json.load(open(CACHE))
        return ({int(k,16): v for k, v in d["bl"].items()},
                {int(k,16): v for k, v in d["wref"].items()})
    d = build()
    json.dump(d, open(CACHE, "w"))
    return ({int(k,16): v for k, v in d["bl"].items()},
            {int(k,16): v for k, v in d["wref"].items()})

if __name__ == "__main__":
    bl, wref = load()
    print("BL targets:", len(bl), " word-ref targets:", len(wref))
    for s in sys.argv[1:]:
        a = int(s, 0)
        print("0x%08X callers(BL)=%s" % (a, ["0x%08X"%x for x in bl.get(a, [])]))
        print("0x%08X word-refs =%s" % (a, ["0x%08X"%x for x in wref.get(a, [])]))
