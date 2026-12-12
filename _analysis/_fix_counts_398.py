# -*- coding: utf-8 -*-
import io
def patch(path, pairs):
    txt = io.open(path, encoding='utf-8').read()
    assert len(txt) > 500, path
    for old, new in pairs:
        assert old in txt, (path, old[:40])
        txt = txt.replace(old, new)
    io.open(path, 'w', encoding='utf-8', newline='\n').write(txt)
    print('patched', path)
patch('docs/PENTAX-K3II-当前入口-2026-12-13.md', [
    ('# 测试 **397 项**（1 项按环境跳过）', '# 测试 **398 项**（1 项按环境跳过）'),
    ('**397 项** → 继续加', '**398 项** → 继续加'),
])
patch('README.md', [
    ('# 测试 **397 项**（1 项按环境跳过）', '# 测试 **398 项**（1 项按环境跳过）'),
    ('**396 过 / 1 跳过**（共 397；', '**397 过 / 1 跳过**（共 398；'),
    ('333 → 397，新增', '333 → 398，新增'),
])
patch('docs/PENTAX-K3II-收口-v15.0-2026-12-13.md', [
    ('| 测试 | **397 项**（入场 333） |', '| 测试 | **398 项**（入场 333） |'),
    ('# 测试 **397 项**', '# 测试 **398 项**'),
    ('| **P6** | 测试 | 333 → **397** |', '| **P6** | 测试 | 333 → **398** |'),
])