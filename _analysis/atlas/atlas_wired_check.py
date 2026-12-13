# -*- coding: utf-8 -*-
r"""接线自检（R5）：确认 FirmwareMenuSource 真的用上了字形图集，且失败时静默回退、像素不变。

三件事：
  1) 真实会话里 capture() 一次 -> src.atlas_status 应为 ok=True 且 primed>0（首访不必逐字重画）；
  2) 同页再抓一次 -> 全命中（只重编码 PNG / 复用）；
  3) 把图集路径指到一个不存在的文件（模拟"图集缺失"）-> 静默回退，**页像素与有图集时逐字节相同**，
     标注（caption / note）一个字都不变。

用法：
  & "C:\...\Python313\python.exe" _analysis/atlas/atlas_wired_check.py
"""

import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
for _p in (ROOT, HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import k3ii.ui.glyph_atlas as GA                                  # noqa: E402
from k3ii.ui.fwmenu import default_stack                         # noqa: E402
from k3ii.ui.screen import FirmwareMenuSource                    # noqa: E402
from k3ii.ui.session import EmulatorSession                      # noqa: E402

PNG = os.path.join(HERE, "_wired_check.png")


def diff_bytes(a, b):
    if len(a) != len(b):
        return max(len(a), len(b))
    return sum(1 for x, y in zip(a, b) if x != y)


def main():
    if not (os.path.exists(os.path.join(ROOT, "_analysis", "p0_image.bin"))
            and os.path.exists(os.path.join(ROOT, "_checkpoints", "boot.k3s"))):
        print("跳过：缺少镜像或检查点")
        return 0
    ses = EmulatorSession().start()
    try:
        ses.boot("checkpoint")
        src = FirmwareMenuSource(ses, PNG, model=default_stack())
        cap1 = src.capture()
        info1 = cap1.get("info") or {}
        buf_atlas = bytes(src._frame.buf)
        print("① 首访（带图集）：render_ms=%.1f drawn=%s cached=%s glyph(hit/miss/draw)=%s/%s/%s"
              % (info1.get("render_ms", -1), info1.get("drawn_rows"),
                 info1.get("cached_rows"), info1.get("glyph_hits"),
                 info1.get("glyph_misses"), info1.get("glyph_draws")))
        print("   atlas_status=%r" % (src.atlas_status,))

        cap2 = src.capture()
        info2 = cap2.get("info") or {}
        print("② 同页再抓：render_ms=%.1f drawn=%s cached=%s"
              % (info2.get("render_ms", -1), info2.get("drawn_rows"),
                 info2.get("cached_rows")))

        orig = GA.default_path
        GA.default_path = lambda: os.path.join(HERE, "_no_such_atlas.bin")
        try:
            src2 = FirmwareMenuSource(ses, PNG, model=default_stack())
            cap3 = src2.capture()
            info3 = cap3.get("info") or {}
            buf_plain = bytes(src2._frame.buf)
        finally:
            GA.default_path = orig
        print("③ 图集缺失（静默回退）：render_ms=%.1f atlas_status=%r"
              % (info3.get("render_ms", -1), src2.atlas_status))

        same = (buf_atlas == buf_plain)
        print("   页像素：图集版 vs 回退版 → %s（差异 %d 字节 / %d 字节）"
              % ("逐字节相同" if same else "**不一致**",
                 diff_bytes(buf_atlas, buf_plain), len(buf_atlas)))
        print("   标注：caption=%r" % (src.caption,))
        print("        note=%r" % ((cap1.get("note") or ""),))
        print("   note 两次一致：%s" % (cap1.get("note") == cap3.get("note")))
        atlas_ok = (src.atlas_status.get("ok") is True
                    and src.atlas_status.get("primed", 0) > 0)
        fallback = src2.atlas_status.get("reason") == "missing"
        print("   判定：图集生效=%r｜回退原因=%r｜像素相同=%r"
              % (atlas_ok, src2.atlas_status.get("reason"), same))
        return 0 if (atlas_ok and fallback and same
                     and cap1.get("note") == cap3.get("note")) else 1
    finally:
        ses.close()
        try:
            os.remove(PNG)
        except OSError:
            pass


if __name__ == "__main__":
    raise SystemExit(main())