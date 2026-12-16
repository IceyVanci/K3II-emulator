# -*- coding: utf-8 -*-
# 仅本机 DSH workspace-write 沙箱会话用（m48 入库，2026-12-17）：
# 沙箱里 Python 3.13 的 os.mkdir(path, mode=0o700) 造出的目录连本进程都 os.scandir 不了
# （PermissionError [WinError 5]）；pytest 的 TempPathFactory.getbasetemp 硬编码 0o700 → 所有
# tmp_path 用例 error（m46 实测 24 errors）。本 shim 把显式 mode 统一按 0o777 创建（继承 ACL），
# 绕过该沙箱行为。**不改项目源码/测试**；不是仓库缺陷。用法见 _analysis/sandbox_gate.py。
import os as _os

_orig_mkdir = _os.mkdir


def _mkdir(path, mode=0o777, *args, **kwargs):
    try:
        return _orig_mkdir(path, 0o777, *args, **kwargs)
    except TypeError:
        return _orig_mkdir(path, *args, **kwargs)


_os.mkdir = _mkdir