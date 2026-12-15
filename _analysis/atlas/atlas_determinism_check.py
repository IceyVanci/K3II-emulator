# -*- coding: utf-8 -*-
r"""图集重建确定性复核（2026-12-15，R3）：不覆盖入库文件，重建到临时文件再逐项比对。

【为什么需要这个脚本】
  * `atlas_build.py` 只支持固定输出路径（`glyph_atlas.default_path()`），没有 --out / 环境变量；
  * 文件头 meta.built_at 是构建时刻字符串，所以**整文件 SHA-256 每次构建都不同**（m39 口径）；
  * 本脚本在内存里把 `atlas_build.default_path` 指到临时路径（**不碰** `_analysis/atlas/glyphs.bin`），
    重建两次：
      A) 正常时间：期望 payload（721 条位图）逐字节相同、仅 header.meta.built_at 不同；
      B) 把 strftime 冻结成入库文件的 built_at：期望**整文件逐字节相同**（证明除 built_at 外全确定）。
  * 同时把重建文件的 header / payload / cells 与入库文件逐项比对，并打印耗时。

用法（Python 3.13）：
  & "C:\Users\16454\AppData\Local\Programs\Python\Python313\python.exe" _analysis/atlas/atlas_determinism_check.py
  # 可选：--workdir <临时目录>  --keep（保留临时文件；默认保留并在结束时打印路径）
"""

import argparse
import hashlib
import importlib.util
import json
import os
import pathlib
import struct
import sys
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TRACKED = HERE / "glyphs.bin"
BUILD = HERE / "atlas_build.py"


def parse_file(path):
    """按 glyph_atlas 文件格式解析：magic / version / header(dict) / payload bytes。"""
    data = pathlib.Path(path).read_bytes()
    if len(data) < 16:
        raise ValueError("文件太短: %d" % len(data))
    magic = data[:8]
    ver, hlen = struct.unpack_from("<II", data, 8)
    header = json.loads(data[16:16 + hlen].decode("utf-8"))
    payload = data[16 + hlen:]
    return {"data": data, "magic": magic, "version": ver,
            "header_len": hlen, "header": header, "payload": payload,
            "file_sha256": hashlib.sha256(data).hexdigest(),
            "payload_sha256": hashlib.sha256(payload).hexdigest(),
            "size": len(data)}


def header_diff(a, b):
    """逐字段 diff（递归到 meta），返回 ['meta.built_at', ...]。"""
    out = []

    def walk(pa, xa, xb):
        for k in sorted(set(xa) | set(xb)):
            p = ("%s.%s" % (pa, k)) if pa else k
            if isinstance(xa.get(k), dict) and isinstance(xb.get(k), dict):
                walk(p, xa[k], xb[k])
            elif xa.get(k) != xb.get(k):
                out.append(p)

    walk("", a, b)
    return out


def load_build_module():
    spec = importlib.util.spec_from_file_location("atlas_build_under_test", str(BUILD))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class _FrozenTime:
    """只冻结 strftime（built_at 的唯一来源），其余 time.* 透传。"""

    def __init__(self, real, frozen):
        self._real = real
        self._frozen = frozen

    def strftime(self, fmt):
        return self._frozen

    def __getattr__(self, name):
        return getattr(self._real, name)


def rebuild(mod, out_path, frozen_built_at=None, label=""):
    real_time = time
    mod.default_path = lambda: pathlib.Path(out_path)
    mod.time = _FrozenTime(real_time, frozen_built_at) if frozen_built_at else real_time
    t0 = time.perf_counter()
    rc = mod.main()
    ms = (time.perf_counter() - t0) * 1000.0
    print("[%s] rc=%s elapsed=%.2f s out=%s" % (label, rc, ms / 1000.0, out_path))
    return rc, ms / 1000.0


def main(argv=None):
    ap = argparse.ArgumentParser(description="图集重建确定性复核（不覆盖入库文件）")
    ap.add_argument("--workdir", default=None,
                    help="临时输出目录（默认 %%TEMP%%/k3ii-atlas-determinism-<stamp>）")
    args = ap.parse_args(argv)

    if not TRACKED.exists():
        print("失败：入库文件不存在 %s" % TRACKED)
        return 2
    if not (ROOT / "_analysis" / "p0_image.bin").exists() or not (ROOT / "_checkpoints" / "boot.k3s").exists():
        print("跳过：缺少 _analysis/p0_image.bin 或 _checkpoints/boot.k3s（两者都不进 git）")
        return 0

    stamp = time.strftime("%Y%m%d-%H%M%S")
    workdir = pathlib.Path(args.workdir or (pathlib.Path(os.environ.get("TEMP", ".")) /
                                            ("k3ii-atlas-determinism-%s" % stamp)))
    workdir.mkdir(parents=True, exist_ok=True)
    normal_path = workdir / "glyphs_rebuilt_normal.bin"
    frozen_path = workdir / "glyphs_rebuilt_frozen_built_at.bin"
    old = parse_file(TRACKED)
    built_at = old["header"].get("meta", {}).get("built_at")
    print("入库文件            : %s" % TRACKED)
    print("入库文件大小/SHA256 : %d B / %s" % (old["size"], old["file_sha256"]))
    print("入库 header payload : %s (payload %d B)" % (old["header"]["payload_sha256"], len(old["payload"])))
    print("入库 built_at       : %r" % (built_at,))
    print("临时目录            : %s" % workdir)
    print("")

    mod = load_build_module()

    print("== A) 正常重建（built_at = 当前时刻）到临时文件 ==")
    rc_a, sec_a = rebuild(mod, normal_path, None, "normal")
    new_a = parse_file(normal_path)
    print("  A 大小/SHA256 : %d B / %s" % (new_a["size"], new_a["file_sha256"]))
    print("  A built_at    : %r" % (new_a["header"].get("meta", {}).get("built_at"),))
    print("")
    print("== B) 冻结 built_at 重建（strftime -> 入库值）到临时文件 ==")
    rc_b, sec_b = rebuild(mod, frozen_path, built_at, "frozen")
    new_b = parse_file(frozen_path)
    print("  B 大小/SHA256 : %d B / %s" % (new_b["size"], new_b["file_sha256"]))
    print("  B built_at    : %r" % (new_b["header"].get("meta", {}).get("built_at"),))
    print("")

    # ---- 逐项比对 ----
    checks = []

    def check(name, cond, detail=""):
        checks.append((name, bool(cond), detail))
        print("  [%s] %s%s" % ("OK" if cond else "FAIL", name,
                               ("  " + detail) if detail else ""))

    print("== C) 比对 ==")
    check("A 正常重建 rc=0 且读回自检通过", rc_a == 0, "rc=%s" % (rc_a,))
    check("B 冻结重建 rc=0 且读回自检通过", rc_b == 0, "rc=%s" % (rc_b,))

    diff_a = header_diff(old["header"], new_a["header"])
    check("A vs 入库：header 仅 meta.built_at 不同", diff_a == ["meta.built_at"], "diff=%r" % (diff_a,))
    check("A vs 入库：payload 逐字节相同", new_a["payload"] == old["payload"],
          "sha256 %s vs %s" % (new_a["payload_sha256"][:16], old["payload_sha256"][:16]))
    check("A vs 入库：payload_sha256 相同", new_a["header"].get("payload_sha256") == old["header"].get("payload_sha256"))
    check("A vs 入库：fingerprint 相同", new_a["header"].get("fingerprint") == old["header"].get("fingerprint"))
    check("A vs 入库：文件 SHA-256 不同（built_at 所致）", new_a["file_sha256"] != old["file_sha256"],
          "%s vs %s" % (new_a["file_sha256"][:16], old["file_sha256"][:16]))
    check("B vs 入库：整文件逐字节相同（SHA-256 相等）", new_b["data"] == old["data"],
          "%s vs %s" % (new_b["file_sha256"][:16], old["file_sha256"][:16]))

    # cells 级（用官方载入端读，避免只信字节）
    from k3ii.ui.glyph_atlas import GlyphAtlas  # noqa: E402  (build 模块已把 ROOT 放 sys.path)
    for label, path in (("入库", TRACKED), ("重建A", normal_path), ("重建B", frozen_path)):
        res = GlyphAtlas.load(path)
        if not res.ok:
            print("  载入 %s 失败: reason=%r" % (label, res.reason))
    r_old = GlyphAtlas.load(TRACKED)
    r_a = GlyphAtlas.load(normal_path)
    r_b = GlyphAtlas.load(frozen_path)
    check("cells 字典：重建A == 入库", r_a.ok and r_old.ok and r_a.atlas.cells == r_old.atlas.cells,
          "%d 条 vs %d 条" % (len(r_a.atlas or {}), len(r_old.atlas or {})))
    check("cells 字典：重建B == 入库", r_b.ok and r_old.ok and r_b.atlas.cells == r_old.atlas.cells,
          "%d 条 vs %d 条" % (len(r_b.atlas or {}), len(r_old.atlas or {})))

    print("")
    print("== D) 耗时 ==")
    print("  A 正常重建 : %.2f s" % sec_a)
    print("  B 冻结重建 : %.2f s" % sec_b)
    print("")
    failed = [n for n, ok, _ in checks if not ok]
    print("== 结论 ==")
    print("  检查 %d 项，失败 %d 项%s" % (len(checks), len(failed),
                                        ("：" + ", ".join(failed)) if failed else ""))
    print("  A 重建文件（仅 built_at 与入库不同）: %s" % normal_path)
    print("  B 重建文件（与入库逐字节相同）    : %s" % frozen_path)
    return 0 if not failed else 1


if __name__ == "__main__":
    raise SystemExit(main())
