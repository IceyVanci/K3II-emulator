# -*- coding: utf-8 -*-
"""R02 · 实测 v2：把 draw_string 的「背景填充」和「字形墨迹」分开量。

v1 的教训：调色板索引 0（黑）写出来是 0xFE000000 ≠ 0，所以「非零像素」量到的是**背景块**，
不是字形。本版按像素值分类：bg=0xFE000000 / fg(白,index7)=0xFEFFFFFF，墨迹 = 非 bg。
"""
import os, sys, struct, zlib

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for p in (ROOT, HERE):
    if p not in sys.path:
        sys.path.insert(0, p)

import profiles
from k3ii.host.fwtext import FirmwareText, DRAW_STRING, CELL_H

IMG = os.path.join(HERE, "p0_image.bin")
BASE = 0x02000000
STRIDE = 320
LINES = 4
PROF = os.environ.get("M22_PROFILE", "P-resume")

BG_BLACK = 0xFE000000      # 调色板 0 = 0xFE000000（fwtext 文档）
FG_WHITE = 0xFEFFFFFF      # 调色板 7 = 0xFEFFFFFF


def words(buf):
    return [int.from_bytes(buf[i:i + 4], "little") for i in range(0, len(buf) - 3, 4)]


def ink_bbox(buf, stride):
    ws = words(buf)
    h = len(ws) // stride
    r0 = r1 = c0 = c1 = None
    n = 0
    for i, v in enumerate(ws):
        if v != BG_BLACK and v != 0:
            r, c = i // stride, i % stride
            n += 1
            r0 = r if r0 is None else min(r0, r)
            r1 = r if r1 is None else max(r1, r)
            c0 = c if c0 is None else min(c0, c)
            c1 = c if c1 is None else max(c1, c)
    if n == 0:
        return None
    return (r0, r1, c0, c1, n)


def value_hist(buf, top=4):
    from collections import Counter
    c = Counter(words(buf))
    return c.most_common(top)


def enc(text):
    out = []
    for i, ch in enumerate(text):
        c = ord(ch)
        out.append((c - 0x1E) & 0xFF if (i == 0 or c < 0x40) else (c + 2) & 0xFF)
    return bytes(out)


def save_png(path, buf, stride, height, scale=3):
    "把墨迹画成白底黑字/黑底白字 PNG（像素放大 scale 倍）。"
    ws = words(buf)
    w, h = stride * scale, height * scale
    raw = b""
    for y in range(h):
        row = bytearray(b"\x00")
        sy = y // scale
        for x in range(w):
            sx = x // scale
            v = ws[sy * stride + sx] if sy * stride + sx < len(ws) else 0
            if v == FG_WHITE:
                row += bytes((255, 255, 255))
            elif v == BG_BLACK or v == 0:
                row += bytes((0, 0, 0))
            else:
                row += bytes((80, 80, 80))
        raw += bytes(row)

    def chunk(tag, data):
        body = tag + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)

    open(path, "wb").write(b"\x89PNG\r\n\x1a\n"
                           + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
                           + chunk(b"IDAT", zlib.compress(raw, 6))
                           + chunk(b"IEND", b""))
    return path


def main():
    cpu, prof = profiles.build(PROF)
    ft = FirmwareText(cpu, stride=STRIDE, size=0x40000)
    print("profile=%s ins=%d" % (PROF, cpu.ins))

    print("\n" + "=" * 78)
    print("试验 A：坐标语义（墨迹外接框；4 行缓冲）")
    print("=" * 78)
    res = {}
    for (line, col) in ((0, 0), (0, 1), (0, 2), (0, 5), (1, 0), (2, 0), (3, 0)):
        buf = ft.draw("A", col, line, lines=LINES, clear=True)
        bb = ink_bbox(buf, STRIDE)
        res[(col, line)] = bb
        print("  col=%-2d line=%-2d → 墨迹 行 %s 列 %s  px=%s"
              % (col, line, ("%d..%d" % (bb[0], bb[1])) if bb else "-",
                 ("%d..%d" % (bb[2], bb[3])) if bb else "-", bb[4] if bb else 0))
    if res[(0, 0)] and res[(0, 1)]:
        print("\n  ⇒ 每 line 的 Δ行 = %d px   【实测】" % (res[(0, 1)][0] - res[(0, 0)][0]))
    if res[(0, 0)] and res[(0, 1)] and res[(1, 0)]:
        print("  ⇒ 每 col 的 Δ列 = %d px（col=0 的墨迹起点 x=%d）【实测】"
              % (res[(1, 0)][2] - res[(0, 0)][2], res[(0, 0)][2]))

    print("\n" + "=" * 78)
    print("试验 B：字符串长度 → 墨迹宽度")
    print("=" * 78)
    for s in ("A", "AB", "ABC", "SHARPNESS"):
        buf = ft.draw(s, 0, 0, lines=LINES, clear=True)
        bb = ink_bbox(buf, STRIDE)
        print("  %-12r len=%d → 列 %3d..%-3d 宽 %3d px  px=%d"
              % (s, len(s), bb[2], bb[3], bb[3] - bb[2] + 1, bb[4]))

    print("\n" + "=" * 78)
    print("试验 C：★ 编码字节直接喂 draw_string 画出来是什么")
    print("=" * 78)
    plain_txt = "SHARPNESS"
    eb = enc(plain_txt)                      # 35 4a 43 54 52 50 47 55 55
    enc_as_latin = "".join(chr(b) for b in eb)
    b_plain = ft.draw(plain_txt, 0, 0, lines=LINES, clear=True)
    b_enc = ft.draw(enc_as_latin, 0, 0, lines=LINES, clear=True)
    for name, buf in (("明文 'SHARPNESS'", b_plain), ("编码字节 %s" % eb.hex(" "), b_enc)):
        bb = ink_bbox(buf, STRIDE)
        print("  %-22s 墨迹框 %s px=%d" % (name, bb, bb[4] if bb else 0))
        print("        像素值直方图 top4: %s" % value_hist(buf))
    print("  两块缓冲是否逐字节相同: %s" % (b_plain == b_enc))
    save_png(os.path.join(HERE, "m22_layout_ink_plain.png"), b_plain, STRIDE, CELL_H * LINES)
    save_png(os.path.join(HERE, "m22_layout_ink_encoded.png"), b_enc, STRIDE, CELL_H * LINES)
    print("  已写 _analysis/_m22_ink_plain.png / _m22_ink_encoded.png（放大 3 倍）")

    print("\n" + "=" * 78)
    print("试验 D：栈上第 3 个字是否影响墨迹（裁剪/列宽？）")
    print("=" * 78)
    dest = ft.base + ft.buf_off
    saddr = ft.base + ft.text_off
    sp = ft.base + ft.stk_off
    uc = ft.uc
    nbytes = STRIDE * CELL_H * LINES * 4
    for p3 in (0, 2, 4, 9, 20):
        uc.mem_write(dest, b"\x00" * nbytes)
        uc.mem_write(saddr, b"SHARPNESS\x00")
        uc.mem_write(sp, struct.pack("<5I", dest, STRIDE, p3, 7, 0))
        ft._call(DRAW_STRING, r0=dest, r1=saddr, r2=0, r3=0, sp=sp)
        bb = ink_bbox(bytes(uc.mem_read(dest, nbytes)), STRIDE)
        print("  p3=%-3d → 墨迹框 %s" % (p3, bb))
    print("\n  渲染调用 %d 次" % ft.calls)


if __name__ == "__main__":
    main()