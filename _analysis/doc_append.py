
# -*- coding: utf-8 -*-
"""安全追加：往大文档末尾追加一段内容，并在写回前做完整性校验。

为什么存在这个脚本：
    2026-12-01 我用「读全文 → 拼接 → 回写」编辑主文档，读取工具在默认参数下
    只返回了文件前一部分，我却当成全文写回，把 261,496 字符的文档截成 30,619 字符。
    这个脚本把那套动作包起来，并强制校验：
      * 追加前记录原文件字节数；
      * 写回后必须满足「新字节数 == 原字节数 + 追加内容字节数」；
      * 不满足就抛异常，绝不覆盖原文件。

用法：
    py _analysis/doc_append.py 目标.md 片段.md
"""
import io
import os
import sys


def append_safely(doc_path: str, snippet_path: str, backup: bool = True) -> int:
    if not os.path.exists(doc_path):
        raise SystemExit("目标不存在: %s" % doc_path)
    if not os.path.exists(snippet_path):
        raise SystemExit("片段不存在: %s" % snippet_path)

    before = os.path.getsize(doc_path)
    if backup:
        bak = doc_path + ".bak"
        with open(doc_path, "rb") as src, open(bak, "wb") as dst:
            dst.write(src.read())

    snippet = io.open(snippet_path, encoding="utf-8").read()
    snip_bytes = len(snippet.encode("utf-8"))

    with open(doc_path, "rb") as f:
        raw = f.read()
    old = raw.decode("utf-8")
    new = old + snippet
    new_raw = new.encode("utf-8")

    if len(new_raw) != before + snip_bytes:
        raise SystemExit(
            "完整性校验失败：原 %d + 片段 %d = %d，但拼出来是 %d。已中止，未写入。"
            % (before, snip_bytes, before + snip_bytes, len(new_raw)))

    tmp = doc_path + ".tmp"
    with open(tmp, "wb") as f:
        f.write(new_raw)
    os.replace(tmp, doc_path)
    return len(new_raw)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("用法: py _analysis/doc_append.py 目标.md 片段.md")
    n = append_safely(sys.argv[1], sys.argv[2])
    print("已追加，新大小 %d 字节" % n)
