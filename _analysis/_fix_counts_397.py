# -*- coding: utf-8 -*-
"""把三个文档里的测试数统一成 397，并让入口文档带上 **N 项** 形式（consistency_check 才会真的核对）。"""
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
    ('& $PY -m pytest tests -q                    # 387 项（1 项按环境跳过）',
     '& $PY -m pytest tests -q                    # 测试 **397 项**（1 项按环境跳过）'),
    ('3. **P6 测试**：387 → 继续加（优先：第二核协议、帧缓存边界、固件字段）。',
     '3. **P6 测试**：**397 项** → 继续加（今天已加：第二核协议 7 项、帧缓存 8 项、固件字段 8 项）。'),
])
patch('README.md', [
    ('& $PY -m pytest tests -q                     # 384 项（1 项按环境跳过）',
     '& $PY -m pytest tests -q                     # 测试 **397 项**（1 项按环境跳过）'),
    ('`pytest tests -q` **383 过 / 1 跳过**（共 384；2026-12-13：333 → 384，新增固件文本库回读校验 12、按键矩阵 23、固件状态字段 8、帧缓存 8）、',
     '`pytest tests -q` **396 过 / 1 跳过**（共 397；2026-12-13：333 → 397，新增固件文本库回读校验 12、按键矩阵 23、固件状态字段 8、帧缓存 8、第二核协议 7、其它边界 3）、'),
])
patch('docs/PENTAX-K3II-收口-v15.0-2026-12-13.md', [
    ('| 测试 | **387 项**（入场 333） |', '| 测试 | **397 项**（入场 333） |'),
    ('& $PY -m pytest tests -q            # 387 项', '& $PY -m pytest tests -q            # 测试 **397 项**'),
    ('| **P6** | 测试 | 333 → 387 |', '| **P6** | 测试 | 333 → **397** |'),
])