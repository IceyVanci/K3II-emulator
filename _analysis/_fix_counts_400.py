# -*- coding: utf-8 -*-
import io
def patch(path, pairs):
    txt = io.open(path, encoding='utf-8').read()
    assert len(txt) > 500, path
    for old, new in pairs:
        assert old in txt, (path, old[:50])
        txt = txt.replace(old, new)
    io.open(path, 'w', encoding='utf-8', newline='\n').write(txt)
    print('patched', path)
patch('docs/PENTAX-K3II-当前入口-2026-12-13.md', [
    ('# 测试 **399 项**（1 项按环境跳过）', '# 测试 **400 项**（1 项按环境跳过）'),
    ('**399 项** → 继续加', '**400 项** → 继续加'),
])
patch('README.md', [
    ('# 测试 **399 项**（1 项按环境跳过）', '# 测试 **400 项**（1 项按环境跳过）'),
    ('**398 过 / 1 跳过**（共 399；', '**399 过 / 1 跳过**（共 400；'),
    ('333 → 399，新增', '333 → 400，新增'),
    ('**744×578，客户区**', '**744×602，客户区**'),
])
patch('docs/PENTAX-K3II-收口-v15.0-2026-12-13.md', [
    ('| 测试 | **399 项**（入场 333） |', '| 测试 | **400 项**（入场 333） |'),
    ('# 测试 **399 项**', '# 测试 **400 项**'),
    ('| **P6** | 测试 | 333 → **399** |', '| **P6** | 测试 | 333 → **400** |'),
    ('744×578 客户区', '744×602 客户区'),
])