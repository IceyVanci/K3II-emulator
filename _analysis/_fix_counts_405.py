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
    ('# 测试 **400 项**（1 项按环境跳过）', '# 测试 **405 项**（1 项按环境跳过）'),
    ('**400 项** → 继续加', '**405 项** → 继续加'),
    ('python run_demo.py --bringup       # 固件显示链：init/claim/setmode/setlayers/upload',
     'python run_demo.py --bringup       # 固件显示链：init/claim/setmode/setlayers/upload\npython run_demo.py --core2         # 第二核按固件协议启动（入口 0x02000200，无需检查点）'),
])
patch('README.md', [
    ('# 测试 **400 项**（1 项按环境跳过）', '# 测试 **405 项**（1 项按环境跳过）'),
    ('**399 过 / 1 跳过**（共 400；', '**404 过 / 1 跳过**（共 405；'),
    ('333 → 400，新增', '333 → 405，新增'),
])
patch('docs/PENTAX-K3II-收口-v15.0-2026-12-13.md', [
    ('| 测试 | **400 项**（入场 333） |', '| 测试 | **405 项**（入场 333） |'),
    ('# 测试 **400 项**', '# 测试 **405 项**'),
    ('| **P6** | 测试 | 333 → **400** |', '| **P6** | 测试 | 333 → **405** |'),
    ('python run_demo.py --fast|--screen|--bringup', 'python run_demo.py --fast|--screen|--bringup|--core2'),
])