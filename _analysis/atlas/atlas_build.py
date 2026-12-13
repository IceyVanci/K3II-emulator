# -*- coding: utf-8 -*-
r"""构建跨会话字形图集：让固件把 0x20..0x86 × 界面配色画一遍，落盘成 _analysis/atlas/glyphs.bin。

【口径】
  * 位图**由固件画**：每个 (字符, 前景, 背景) 调一次 fwtext.FirmwareText.draw -> 固件 draw_string
    0x0282AC54 + 字库 0x029E1170/0x029E1314；本脚本只负责"点单"和"打包"。
  * 与 k3ii/ui/glyph_cache.py 完全同源：走 GlyphCache.with_drawer + render_char，
    所以入图集的字节 = 将来命中时贴出来的字节。
  * 指纹 = 镜像 SHA-256 前 16 hex + 渲染器入口/glyph_blit 地址 + 渲染器内存摘要 + 单元几何；
    载入端（k3ii/ui/glyph_atlas.py）字段不全等就不复用。

【重建命令】（任何一次改动固件镜像/字体/配色之后都要重建）
  & "C:\Users\16454\AppData\Local\Programs\Python\Python313\python.exe" _analysis/atlas/atlas_build.py

【耗时】P-resume 轮廓下 721 次固件 draw_string ≈ 20–30 s（本机实测见脚本输出）。
"""

import os
import sys
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
for _p in (ROOT, os.path.join(ROOT, "_analysis")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from k3ii.host.fwtext import FirmwareText                       # noqa: E402
from k3ii.ui.glyph_atlas import (PRINTABLE, UI_COLOURS, GlyphAtlas,   # noqa: E402
                                 atlas_keys, default_path,
                                 digest_image_file, make_fingerprint,
                                 renderer_digest)
from k3ii.ui.glyph_cache import GlyphCache                      # noqa: E402

IMAGE = os.path.join(ROOT, "_analysis", "p0_image.bin")
CKPT = os.path.join(ROOT, "_checkpoints", "boot.k3s")
STRIDE = 384
PROFILE = "P-resume"


def main():
    if not (os.path.exists(IMAGE) and os.path.exists(CKPT)):
        print("跳过：缺少 _analysis/p0_image.bin 或 _checkpoints/boot.k3s（两者都不进 git）")
        return 0
    import profiles

    t_all = time.perf_counter()
    t0 = time.perf_counter()
    cpu, prof = profiles.build(PROFILE)
    build_machine_ms = (time.perf_counter() - t0) * 1000.0

    t0 = time.perf_counter()
    image_sha16 = digest_image_file(IMAGE)
    rdigest = renderer_digest(cpu)
    fp = make_fingerprint(image_sha16=image_sha16, renderer_digest=rdigest)
    fp_ms = (time.perf_counter() - t0) * 1000.0

    drawer = FirmwareText(cpu, stride=STRIDE, size=0x80000)
    cache = GlyphCache.with_drawer(drawer, stride=STRIDE)
    keys = list(atlas_keys(PRINTABLE, UI_COLOURS))

    t0 = time.perf_counter()
    atlas = GlyphAtlas.build_from_cache(
        cache, keys, fingerprint=fp,
        meta={"built_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
              "profile": PROFILE,
              "build_script": "_analysis/atlas/atlas_build.py",
              "chars": "0x20..0x86（%d 个）" % len(PRINTABLE),
              "colours": [list(c) for c in UI_COLOURS],
              "renderer": "firmware/draw_string 0x0282AC54 + glyph_blit 0x0282A940",
              "note": "固件字库渲染 · 宿主触发（非自然调度）；位图由固件画，本脚本只采集"})
    build_ms = (time.perf_counter() - t0) * 1000.0

    path = default_path()
    t0 = time.perf_counter()
    info = atlas.save(path)
    save_ms = (time.perf_counter() - t0) * 1000.0

    # ---- 立刻从磁盘读回来逐字节自检（序列化不能有损）----
    t0 = time.perf_counter()
    res = GlyphAtlas.load(path, expect=fp)
    reload_ms = (time.perf_counter() - t0) * 1000.0
    same = res.ok and res.atlas.cells == atlas.cells

    print("镜像 SHA-256 前 16 hex : %s" % image_sha16)
    print("渲染器内存摘要          : %s" % rdigest)
    print("轮廓                    : %s（%s）" % (PROFILE, prof["note"]))
    print("条目                    : %d 个 (字符,前景,背景) 组合；每格 %d 字节"
          % (len(atlas), atlas.cell_bytes))
    print("覆盖字符                : %d 个（0x%02X..0x%02X）× %d 组配色"
          % (len(PRINTABLE), ord(PRINTABLE[0]), ord(PRINTABLE[-1]), len(UI_COLOURS)))
    print("固件 draw_string 调用   : %d 次" % drawer.calls)
    print("耗时                    : 建立机器 %.0f ms / 指纹 %.1f ms / 采集 %.0f ms"
          " / 写盘 %.1f ms / 读回 %.1f ms" % (build_machine_ms, fp_ms, build_ms,
                                             save_ms, reload_ms))
    print("文件                    : %s" % info["path"])
    print("文件大小                : %d 字节（原始 entries_blob %d 字节，压缩比 %.1f%%）"
          % (info["bytes"], info["payload_bytes"],
             100.0 * info["bytes"] / max(1, info["payload_bytes"])))
    print("文件 SHA-256            : %s" % info["file_sha256"])
    print("读回自检                : %s（%r）" % ("逐字节相同" if same else "**不一致**", res.reason))
    print("总计                    : %.1f s" % (time.perf_counter() - t_all))
    return 0 if same else 1


if __name__ == "__main__":
    raise SystemExit(main())
