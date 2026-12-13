# -*- coding: utf-8 -*-
"""跨会话字形图集（R5）：把固件画出来的 24×48 字形位图落盘，下一个进程直接复用。

【它是什么 / 不是什么】
  是：把 k3ii/ui/glyph_cache.py 在内存里攒出来的 (字符, 前景, 背景) -> 4608 字节位图
      原样写进一个文件；下一个进程启动先读这个文件，于是**冷启动首访不必再让固件逐字画**。
  不是：不是"宿主自己造字"。图集里每一个像素都是固件 draw_string 0x0282AC54 +
      字库 0x029E1170/0x029E1314 画出来的，本模块只负责搬运。图集命中不改变任何标注：
      界面仍须写「固件字库渲染 · 宿主触发（非自然调度）」。

【正确性边界（可判定，不是"看起来一样"）】
  * 图集条目必须与"同一 (字符,前景,背景) 现场让固件画一次"**逐字节相同**；
  * 用图集拼出来的一页必须与"整页直调固件"画出来的页**逐字节相同**（差异字节 0）。
  验收脚本 _analysis/atlas/atlas_bench.py 每次运行都重算这两条，不引用历史数据。

【指纹：不匹配就不复用（fail-closed）】
  条目只在"同一固件镜像 + 同一渲染器"下有效。文件头带指纹，expect 里的字段必须
  在图集里**存在且相等**，缺字段也算不匹配：
    image_sha16       镜像 SHA-256 的前 16 个 hex（_analysis/p0_image.bin）
    renderer_entry    draw_string 入口地址（0x0282AC54）
    glyph_blit        glyph_blit 入口地址（0x0282A940）
    renderer_digest   从**已加载的镜像**读四段各 256 字节（draw_string / glyph_blit /
                      字库偏移表 0x029E1170 / 字库命令流 0x029E1314）+ 调色板前 16 个
                      32 位色，拼起来取 SHA-256 前 16 hex —— 共 1,088 字节，约 0.1 ms。
                      比"整包哈希"更贴近真正决定像素的那段代码，也覆盖"渲染器相同但字库不同"
    cell_w/cell_h/bpp/col_origin_px   单元几何（24×48×4，列起点 24 px）

【文件格式（小端；同样内容 -> 同样字节，便于比对与复现）】
  偏移 0    8 字节魔数 b"K3IIGLY0"
  偏移 8    u32 format_version
  偏移 12   u32 header_len
  偏移 16   header: UTF-8 JSON（sort_keys=True，ASCII），字段见 _header()
  之后      payload = zlib.compress(entries_blob, 6)
  entries_blob: u32 count，然后 count × (u32 码位, u8 前景, u8 背景, u32 cell_bytes, cell)
  条目按 (码位, 前景, 背景) 升序；header 带 payload_sha256 / entries / cell_bytes，读时逐项校验。
  任何校验失败（魔数/版本/长度/哈希/条目数/单元尺寸）都返回 ok=False 且**不给图集对象**，
  调用方只能退回"让固件重画"，绝不会拿到半张图集。

【接口】
    fp    = make_fingerprint(image_sha16=image_digest(data), renderer_digest=renderer_digest(cpu))
    atlas = GlyphAtlas.build_from_cache(glyph_cache, atlas_keys(PRINTABLE, UI_COLOURS),
                                        fingerprint=fp, meta={"built_at": ...})
    info  = atlas.save(default_path())          # {"bytes","file_sha256","entries",…}
    res   = GlyphAtlas.load(default_path(), expect=fp)
    if res.ok:  res.atlas.prime(glyph_cache)    # 把条目灌进 GlyphCache（此后命中=纯拷贝）

【已知边界】
  * prime() 需要 GlyphCache 的 _cells 字典（glyph_cache.py 文件头已写清键/值形状）；
    本模块**不改** glyph_cache.py，接线由调用方做（见 _analysis/atlas/REPORT-2026-12-14.md）。
  * 图集只覆盖被采集的 (字符, 前景, 背景) 组合；没覆盖的组合仍然现场让固件画（正确性不变，只是慢）。
  * .gitignore 忽略 *.bin，图集文件不进 git —— 重建只需跑构建脚本（约 1 分钟，见报告）。
"""

import hashlib
import json
import os
import pathlib
import struct
import time
import zlib

MAGIC = b"K3IIGLY0"          # 8 字节：K3II + GLYPH + 格式族 0
FORMAT_VERSION = 1
COMPRESS_LEVEL = 6           # zlib 级别：6 是"体积/耗时"折中，解压只在启动时做一次

# 与 k3ii/host/fwtext.py 的实测常量同源；这里**不 import 它**，本模块可脱离模拟器单测。
RENDERER_ENTRY = 0x0282AC54      # draw_string（固件文本渲染入口）
GLYPH_BLIT = 0x0282A940          # glyph_blit（2bpp 命令流 -> 32bpp 像素）
FONT_TABLE = 0x029E1170          # 字库偏移表（glyph -> 命令流地址）
GLYPH_STREAM = 0x029E1314        # 字库 2bpp 命令流（fwtext 文件头实测地址）
PALETTE_TABLE = 0x029E399C       # 调色板（索引 -> 0xFE00RRGG 这类 32 位值）
PROBE_BYTES = 0x100              # 指纹探测窗口（每个函数入口读取的字节数）
PALETTE_PROBE_WORDS = 16         # 调色板探测词数
PROBE_REGIONS = (                # 渲染器指纹读的四段：代码两段 + 字库两段
    (RENDERER_ENTRY, PROBE_BYTES),
    (GLYPH_BLIT, PROBE_BYTES),
    (FONT_TABLE, PROBE_BYTES),
    (GLYPH_STREAM, PROBE_BYTES),
)

CELL_W, CELL_H, BPP = 24, 48, 4  # 单元几何（与 glyph_cache / fwtext 一致）
COL_ORIGIN_PX = 24               # 列参数 0 对应的像素 x（固件列 1 基）

# 固件字库能画的字符区间（draw_string 内部范围检查 0x20..0x86）。
CH_MIN, CH_MAX = 0x20, 0x86
PRINTABLE = "".join(chr(c) for c in range(CH_MIN, CH_MAX + 1))

# 界面实际用到的 (前景, 背景) 调色板索引对。来源：
#   fwmenu.MenuModel.page  -> 标题 (6,0) 青、导航 (7,0) 白、条目 (10,0) 浅灰、
#                             选中反显 (0,7)、提示行 (1,0) 橙；
#   screen.fw_text_page     -> 标题 (7,0)、TICK (2,0) 绿、INS (1,0) 橙；
#   fwmenu.palette / glyph_cache.PALETTE_NAMES -> 另含 (3,0) 黄。
UI_COLOURS = ((6, 0), (7, 0), (10, 0), (0, 7), (1, 0), (2, 0), (3, 0))

_ADDRESS_FIELDS = ("renderer_entry", "glyph_blit")
_INT_FIELDS = ("cell_w", "cell_h", "bpp", "col_origin_px")
_ENTRY_HEADER = struct.calcsize("<IBBI")   # 每条目前 10 字节：码位 u32 + 前景 u8 + 背景 u8 + 长度 u32


# ---- 指纹 ------------------------------------------------------------
def image_digest(image_bytes):
    """镜像 SHA-256 的前 16 个 hex（P0 镜像的稳定身份）。"""
    return hashlib.sha256(bytes(image_bytes)).hexdigest()[:16]


def digest_image_file(path, chunk=1 << 20):
    """流式算镜像 SHA-256 前 16 hex（16 MB 镜像约 20 ms，比整包读进内存省）。"""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            block = f.read(chunk)
            if not block:
                break
            h.update(block)
    return h.hexdigest()[:16]


def renderer_digest_from_memory(mem_read, regions=PROBE_REGIONS,
                                palette=PALETTE_TABLE, words=PALETTE_PROBE_WORDS):
    """只用 mem_read(addr, n) -> bytes 就能算的渲染器指纹（测试可注入假内存）。

    覆盖面 = draw_string 代码 + glyph_blit 代码 + 字库偏移表 + 字库命令流（各 PROBE_BYTES）
            + 调色板前 words 个 32 位色。
    这些正是"字形位图长什么样"的决定因素：**换镜像/换字库/换调色板，指纹必然变**。
    """
    h = hashlib.sha256()
    for addr, n in regions:
        h.update(bytes(mem_read(int(addr), int(n))))
    h.update(bytes(mem_read(int(palette), 4 * int(words))))
    return h.hexdigest()[:16]


def renderer_digest(cpu, **kw):
    """从已加载的机器里算渲染器指纹；cpu 可以是 Cpu，也可以是 unicorn.Uc。"""
    mu = getattr(cpu, "mu", cpu)
    return renderer_digest_from_memory(lambda a, n: bytes(mu.mem_read(a, n)), **kw)


def _addr_text(v):
    return "0x%08X" % int(v)


def make_fingerprint(image_sha16=None, renderer_digest=None, cell_w=CELL_W,
                     cell_h=CELL_H, bpp=BPP, col_origin_px=COL_ORIGIN_PX,
                     renderer=RENDERER_ENTRY, blit=GLYPH_BLIT):
    """拼一个图集指纹字典。两个摘要都是可选：给了哪个就校验哪个（缺的字段视为不校验）。"""
    fp = {"renderer_entry": _addr_text(renderer), "glyph_blit": _addr_text(blit),
          "cell_w": int(cell_w), "cell_h": int(cell_h), "bpp": int(bpp),
          "col_origin_px": int(col_origin_px)}
    if image_sha16 is not None:
        fp["image_sha16"] = str(image_sha16).lower()
    if renderer_digest is not None:
        fp["renderer_digest"] = str(renderer_digest).lower()
    return fp


def _norm_field(key, value):
    if key in _ADDRESS_FIELDS:
        if not isinstance(value, str):
            return int(value)
        try:
            return int(value, 0)
        except ValueError:
            return int(value, 16)   # "0282AC54" 这种没写 0x 的也按十六进制理解
    if key in _INT_FIELDS:
        return int(value)
    return str(value).lower()


def diff_fingerprint(expect, actual):
    """逐字段比较指纹；返回 [(字段, 期望, 实际)]，实际为 None 表示图集里缺该字段。

    只比较 expect 里出现的字段 —— 但**缺字段也算不匹配**（旧图集没有新字段时必须重建）。
    """
    expect = expect or {}
    actual = actual or {}
    out = []
    for key in sorted(expect):
        if key not in actual:
            out.append((key, expect[key], None))
            continue
        try:
            same = _norm_field(key, expect[key]) == _norm_field(key, actual[key])
        except (TypeError, ValueError):
            same = expect[key] == actual[key]
        if not same:
            out.append((key, expect[key], actual[key]))
    return out


def atlas_keys(chars=PRINTABLE, colours=UI_COLOURS):
    """生成 (字符, 前景, 背景) 组合序列。3×(103 字 × 7 组) 这种规模够界面用。"""
    for ch in chars:
        if len(ch) != 1:
            raise ValueError("图集键的字符必须是单字符：%r" % (ch,))
        for fg, bg in colours:
            yield (ch, int(fg), int(bg))


def default_path():
    """默认图集位置：<仓库>/_analysis/atlas/glyphs.bin（.gitignore 忽略 *.bin，需脚本重建）。"""
    return pathlib.Path(__file__).resolve().parents[2] / "_analysis" / "atlas" / "glyphs.bin"


def _resolve_colour(value):
    """颜色名 -> 调色板索引（"white" 与 7 是同一条目）；未知值原样返回。"""
    from .glyph_cache import PALETTE_NAMES

    return PALETTE_NAMES.get(value, value) if isinstance(value, str) else value


# ---- 载入结果 --------------------------------------------------------
class LoadResult:
    """load()/from_bytes() 的返回值：ok 为真才带 atlas，否则只带原因与细节。"""

    __slots__ = ("ok", "reason", "atlas", "detail", "load_ms")

    def __init__(self, ok, reason, atlas=None, detail=None, load_ms=0.0):
        self.ok = bool(ok)
        self.reason = reason          # "ok" / "missing" / "magic" / "version" / "header"
        #                                 / "truncated" / "payload-sha" / "payload"
        #                                 / "entries" / "cell-size" / "fingerprint"
        self.atlas = atlas            # 只有 ok 才非 None（fail-closed）
        self.detail = detail
        self.load_ms = float(load_ms)

    def __bool__(self):
        return self.ok

    def __repr__(self):
        return ("LoadResult(ok=%r, reason=%r, entries=%s, load_ms=%.1f, detail=%r)"
                % (self.ok, self.reason,
                   None if self.atlas is None else len(self.atlas), self.load_ms,
                   self.detail))


class GlyphAtlas:
    """(字符, 前景, 背景) -> 24×48×4 字节位图 的**落盘**集合（与 GlyphCache 的键形状一致）。"""

    def __init__(self, cells=None, fingerprint=None, meta=None):
        self.cells = {}
        self.fingerprint = dict(fingerprint or {})
        self.meta = dict(meta or {})
        for key, cell in (cells or {}).items():
            self.add(*key, cell=cell)

    # ---- 几何 ------------------------------------------------------
    @property
    def cell_bytes(self):
        fp = self.fingerprint
        return (int(fp.get("cell_w", CELL_W)) * int(fp.get("cell_h", CELL_H))
                * int(fp.get("bpp", BPP)))

    def geometry(self):
        fp = self.fingerprint
        return (int(fp.get("cell_w", CELL_W)), int(fp.get("cell_h", CELL_H)),
                int(fp.get("bpp", BPP)))

    # ---- 构造 ------------------------------------------------------
    def add(self, ch, fg, bg, cell):
        """加入一条目（校验单字符 / 颜色范围 / 位图长度），返回位图。"""
        if isinstance(ch, int):
            ch = chr(ch)
        ch = str(ch)
        if len(ch) != 1:
            raise ValueError("图集键的字符必须是单字符：%r" % (ch,))
        fg, bg = int(fg), int(bg)
        for name, v in (("前景色", fg), ("背景色", bg)):
            if not 0 <= v <= 0xFF:
                raise ValueError("%s 必须是 0..255 的调色板索引：%r" % (name, v))
        cell = bytes(cell)
        if len(cell) != self.cell_bytes:
            raise ValueError("字形位图长度 %d != %d（%r）"
                             % (len(cell), self.cell_bytes, (ch, fg, bg)))
        self.cells[(ch, fg, bg)] = cell
        return cell

    @classmethod
    def build_from_cache(cls, cache, keys, fingerprint=None, meta=None):
        """用**已有的 GlyphCache** 把 keys 全部画出来（未命中才真的调固件），装成图集。

        走 cache.render_char 是刻意的：它保证入图集的字节与"命中时贴出来的字节"完全同源。
        """
        atlas = cls(fingerprint=fingerprint, meta=meta)
        for ch, fg, bg in keys:
            atlas.add(ch, fg, bg, cache.render_char(ch, fg, bg))
        return atlas

    # ---- 查询 ------------------------------------------------------
    def coverage(self, rows):
        """一页 rows=[(文本, 前景, 背景, …)] 的覆盖率（用来决定"这页能不能全从图集拼"）。"""
        cells = keys = 0
        missing, seen = [], set()
        for row in rows:
            text, fg, bg = row[0], _resolve_colour(row[1]), _resolve_colour(row[2])
            for ch in str(text):
                cells += 1
                key = (ch, int(fg), int(bg))
                if key in seen:
                    continue
                seen.add(key)
                keys += 1
                if key not in self.cells:
                    missing.append(key)
        return {"cells": cells, "keys": keys, "missing": missing,
                "missing_cells": (sum(1 for row in rows for ch in str(row[0])
                                   if (ch, int(_resolve_colour(row[1])),
                                       int(_resolve_colour(row[2]))) in missing)),
                "covered": not missing}

    def prime(self, cache):
        """把图集条目灌进一个 GlyphCache（只补空缺，不覆盖已经画过的），返回新灌入条数。

        优先走 GlyphCache.seed()（2026-12-14 起是官方 API）；老缓存没有 seed() 时才回退到
        直接填 _cells（形状见 glyph_cache.py 文件头）。cell 尺寸不一致直接拒绝，不赌"差不多"。
        """
        seed = getattr(cache, "seed", None)
        if callable(seed):
            return int(seed(self.cells))
        cells = getattr(cache, "_cells", None)
        if not isinstance(cells, dict):
            raise TypeError("prime() 需要一个 GlyphCache（带 _cells 字典）；收到 %s"
                            % type(cache).__name__)
        want = int(getattr(cache, "cell_bytes", -1))
        if want != self.cell_bytes:
            raise ValueError("单元尺寸不符：图集 %d 字节，缓存 %d 字节"
                             % (self.cell_bytes, want))
        added = 0
        for key, cell in self.cells.items():
            if key not in cells:
                cells[key] = cell
                added += 1
        return added

    # ---- 序列化 ----------------------------------------------------
    def _entries_blob(self):
        out = [struct.pack("<I", len(self.cells))]
        for (ch, fg, bg) in sorted(self.cells, key=lambda k: (ord(k[0]), k[1], k[2])):
            cell = self.cells[(ch, fg, bg)]
            out.append(struct.pack("<IBBI", ord(ch), fg, bg, len(cell)))
            out.append(cell)
        return b"".join(out)

    def _header(self, blob, comp_bytes):
        return {
            "magic": MAGIC.decode("ascii"),
            "format_version": FORMAT_VERSION,
            "cell_bytes": self.cell_bytes,
            "entries": len(self.cells),
            "payload_bytes": len(blob),
            "stored_bytes": comp_bytes,
            "payload_sha256": hashlib.sha256(blob).hexdigest(),
            "code_points": ([min(ord(k[0]) for k in self.cells),
                             max(ord(k[0]) for k in self.cells)] if self.cells else []),
            "fingerprint": self.fingerprint,
            "meta": self.meta,
        }

    def to_bytes(self):
        """序列化（确定性：同样的 cells / fingerprint / meta -> 同样的字节）。"""
        blob = self._entries_blob()
        comp = zlib.compress(blob, COMPRESS_LEVEL)
        header = json.dumps(self._header(blob, len(comp)), sort_keys=True,
                            ensure_ascii=True, separators=(",", ":")).encode("utf-8")
        return (MAGIC + struct.pack("<II", FORMAT_VERSION, len(header)) + header + comp)

    def save(self, path):
        """写文件（先写 .tmp 再 os.replace，断电/中断不会留下半张图集）。返回描述字典。"""
        path = pathlib.Path(path)
        data = self.to_bytes()
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_name(path.name + ".tmp")
        with open(tmp, "wb") as f:
            f.write(data)
        os.replace(tmp, path)
        return {"path": str(path), "bytes": len(data),
                "file_sha256": hashlib.sha256(data).hexdigest(),
                "entries": len(self.cells), "cell_bytes": self.cell_bytes,
                "payload_bytes": len(self._entries_blob())}

    @classmethod
    def from_bytes(cls, data, expect=None):
        """反序列化 + 全量校验；任何一项失败都返回 ok=False（且不给图集对象）。"""
        t0 = time.perf_counter()
        data = bytes(data)

        def fail(reason, detail=None):
            return LoadResult(False, reason, None, detail,
                              (time.perf_counter() - t0) * 1000.0)

        if len(data) < 16:
            return fail("truncated", {"bytes": len(data)})
        if data[:8] != MAGIC:
            return fail("magic", {"head": data[:8]})
        version, hlen = struct.unpack_from("<II", data, 8)
        if version != FORMAT_VERSION:
            return fail("version", {"file_version": version, "code_version": FORMAT_VERSION})
        if 16 + hlen > len(data):
            return fail("truncated", {"header_len": hlen, "bytes": len(data)})
        try:
            header = json.loads(data[16:16 + hlen].decode("utf-8"))
        except (UnicodeDecodeError, ValueError) as exc:
            return fail("header", str(exc))
        if not isinstance(header, dict):
            return fail("header", {"type": type(header).__name__})
        payload = data[16 + hlen:]
        want_sha = header.get("payload_sha256")
        try:
            blob = zlib.decompress(payload)
        except zlib.error as exc:
            return fail("payload", str(exc))
        if want_sha and hashlib.sha256(blob).hexdigest() != want_sha:
            return fail("payload-sha", {"header": want_sha,
                                        "actual": hashlib.sha256(blob).hexdigest()})
        if len(blob) < 4:
            return fail("truncated", {"blob_bytes": len(blob)})
        count = struct.unpack_from("<I", blob, 0)[0]
        if count != int(header.get("entries", -1)):
            return fail("entries", {"count": count, "header": header.get("entries")})
        cell_bytes = int(header.get("cell_bytes", -1))
        atlas = cls(fingerprint=header.get("fingerprint") or {}, meta=header.get("meta") or {})
        if cell_bytes != atlas.cell_bytes:
            return fail("cell-size", {"header": cell_bytes, "fingerprint": atlas.cell_bytes})
        off = 4
        try:
            for index in range(count):
                code, fg, bg, n = struct.unpack_from("<IBBI", blob, off)
                off += _ENTRY_HEADER
                if n != cell_bytes or off + n > len(blob):
                    return fail("cell-size", {"index": index, "declared": n,
                                              "expected": cell_bytes,
                                              "remaining": len(blob) - off})
                atlas.cells[(chr(code), fg, bg)] = blob[off:off + n]
                off += n
        except struct.error as exc:
            return fail("truncated", str(exc))
        if off != len(blob):
            return fail("entries", {"consumed": off, "blob_bytes": len(blob)})
        diffs = diff_fingerprint(expect, atlas.fingerprint) if expect else []
        if diffs:
            return fail("fingerprint", diffs)
        res = LoadResult(True, "ok", atlas, {"entries": len(atlas)},
                         (time.perf_counter() - t0) * 1000.0)
        return res

    @classmethod
    def load(cls, path, expect=None):
        """从磁盘读图集；文件不存在返回 reason="missing"（不是异常）。"""
        t0 = time.perf_counter()
        path = pathlib.Path(path)
        try:
            data = path.read_bytes()
        except OSError as exc:
            return LoadResult(False, "missing", None, {"path": str(path), "error": str(exc)},
                              (time.perf_counter() - t0) * 1000.0)
        res = cls.from_bytes(data, expect=expect)
        res.load_ms = (time.perf_counter() - t0) * 1000.0
        return res

    def __len__(self):
        return len(self.cells)

    def __repr__(self):
        return "GlyphAtlas(entries=%d, cell_bytes=%d, fingerprint=%r)" % (
            len(self.cells), self.cell_bytes, self.fingerprint)
