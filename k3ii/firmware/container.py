"""三段定长 XOR 容器解码。

算法依据：docs/PENTAX-四机型对比-2026-11-27.md §2（本轮实测复核）。
关键细节（曾经踩过）：每块的 XOR 掩码是 (key[k] - rel)，其中 rel 是
**相对所在区段 base 的偏移**，不是文件绝对偏移。副镜像区若用绝对偏移会解错
（实测：大端字和变成 0xFFFEBB36，而不是 0）。
"""

BLOCK = 0x80
WORD = 0xFFFFFFFF

SECONDARY = {0x100F000: 0x1000000, 0x200F000: 0x2000000}


def _key(iv: bytes) -> list:
    if len(iv) != 16:
        raise ValueError("IV must be 16 bytes")
    w = [int.from_bytes(iv[i * 4:(i + 1) * 4], "little") for i in range(4)]
    a = (w[0] + (~w[2] & WORD)) & WORD
    b = (w[1] + (~w[3] & WORD)) & WORD
    terms = (a, b, (~a) & WORD, (~b) & WORD)
    key = [0] * 32
    for j in range(4):
        for d in range(2):
            delta = w[j] if d == 0 else -w[j]
            for i in range(4):
                key[j * 8 + d * 4 + i] = (terms[i] + delta - 1) & WORD
    return key


def _decode_region(buf: bytearray, base: int, iv_off: int, start: int, length: int) -> None:
    if length % BLOCK or start % BLOCK:
        raise ValueError("region must be 0x80 aligned")
    key = _key(bytes(buf[base + iv_off: base + iv_off + 16]))
    for rel in range(start, start + length, BLOCK):
        off = base + rel
        for k in range(BLOCK // 4):
            w = int.from_bytes(buf[off + k * 4: off + k * 4 + 4], "little")
            w = (w ^ ((key[k] - rel) & WORD)) & WORD
            buf[off + k * 4: off + k * 4 + 4] = w.to_bytes(4, "little")


def decode(data: bytes) -> bytes:
    size = len(data)
    if size not in SECONDARY:
        raise ValueError("unsupported package size 0x%X" % size)
    secondary = SECONDARY[size]
    buf = bytearray(data)
    _decode_region(buf, 0, 0x100, 0x0, 0x100)
    _decode_region(buf, 0, 0x100, 0x200, secondary - 0x200)
    _decode_region(buf, secondary, 0, 0x80, size - secondary - 0x80)
    return bytes(buf)
