# -*- coding: utf-8 -*-
"""把「任务类表」导出成稳定产物：_analysis/task_classes.md 与 .json

为什么要有它：
    2026-12-05 凌晨实测发现 TCB+0x0C 指向一个 C++ 对象，对象 +0x00 是 vtable，
    vtable[2] 是任务类的主执行方法（可能是 this 调整 thunk）。一夜之间摸到 66 个类，「认类」
    成了下一阶段的关键动作。但那个结论散在一堆一次性脚本里，换个会话就得重来。
    这里把它固化成一条命令，输出可读表 + 机器可读 JSON。

用法：
    & $PY -u _analysis/task_classes.py
"""
import sys, os, json
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from k3ii.engine import snapshot as S
img = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
BASE = 0x02000000
IMG_LO, IMG_HI = 0x02000000, 0x03010000
TB, ST = 0x409F8008, 0xF0
def rd(a): return int.from_bytes(img[a-BASE:a-BASE+4], 'little')
def sxt(v, b): return v - (1 << b) if v & (1 << (b-1)) else v
def resolve(a, depth=0):
    '剥 this 调整 thunk：sub r0,r0,#N ; b/bl <target>'
    if depth > 3 or not (IMG_LO <= a < IMG_HI) or a % 4: return a
    if (rd(a) & 0xFFFFF000) != 0xE2400000: return a
    w1 = rd(a + 4)
    if (w1 & 0xFF000000) == 0xEA000000 or (w1 & 0x0F000000) == 0x0B000000:
        return resolve((a + 8 + (sxt(w1 & 0xFFFFFF, 24) << 2)) & 0xFFFFFFFF, depth + 1)
    return a
def main():
    cpu, _ = S.restore(img, S.read(os.path.join(root, '_checkpoints', 'boot.k3s')),
                       mode='strict', with_devices=True)
    mu = cpu.mu
    def u32(a):
        try: return int.from_bytes(bytes(mu.mem_read(a, 4)), 'little')
        except Exception: return None
    def u8(a):
        try: return bytes(mu.mem_read(a, 1))[0]
        except Exception: return -1
    classes = {}
    for slot in range(96):
        t = TB + slot * ST
        st = u8(t + 0x3B)
        if st <= 0: continue
        obj = u32(t + 0x0C)
        if not (0x40000000 <= (obj or 0) < 0x40C00000): continue
        vt = u32(obj)
        if not (vt and IMG_LO <= vt < IMG_HI): continue
        ents = []
        for k in range(0, 0x40, 4):
            v = u32(vt + k)
            if v is None or v == 0 or v > 0xFFFFFFF0: break
            ents.append(v)
        c = classes.setdefault(vt, {'vtable': vt, 'slots': [], 'obj': obj,
                                    'entries': ents, 'ids': [], 'stack': set(), 'state': set()})
        c['slots'].append(slot)
        c['ids'].append(u32(obj + 0x04))
        c['stack'].add(u32(obj + 0x0C))
        c['state'].add(st)
    rows = []
    for i, (vt, c) in enumerate(sorted(classes.items())):
        run_raw = c['entries'][2] if len(c['entries']) > 2 else 0
        rows.append(dict(
            cls='C%02d' % i,
            vtable='0x%08X' % vt,
            slots=c['slots'],
            ids=c['ids'],
            stack=sorted(x for x in c['stack'] if x is not None),
            entries=['0x%08X' % e for e in c['entries']],
            run_raw='0x%08X' % run_raw,
            run='0x%08X' % resolve(run_raw),
        ))
    # Markdown
    md = ['# 任务类表（自动生成，勿手改）', '',
          '生成命令：`& $PY -u _analysis/task_classes.py`', '',
          '- 数据来源：`_checkpoints/boot.k3s` 的 TCB 表（基址 0x409F8008，步长 0xF0）',
          '- `TCB+0x0C` = 任务上下文对象；对象 `+0x00` = vtable；`vtable[2]` = 主执行方法',
          '- `run` 列已剥掉 this 调整 thunk（`sub r0,r0,#N; b/bl target`）', '',
          '| 类 | vtable | 槽 | 对象 ID | 栈大小 | vtable[2] (run) | 剥壳后 |',
          '|---|---|---|---|---|---|---|']
    for r in rows:
        md.append('| %s | %s | %s | %s | %s | %s | %s |' % (
            r['cls'], r['vtable'], ','.join(str(s) for s in r['slots']),
            ','.join(str(i) for i in r['ids']),
            ','.join('0x%X' % s for s in r['stack']),
            r['run_raw'], r['run']))
    md += ['', '共 **%d** 个任务类。' % len(rows), '']
    open(os.path.join(here, 'task_classes.md'), 'w', encoding='utf-8').write('\n'.join(md))
    json.dump(rows, open(os.path.join(here, 'task_classes.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    print('已写 _analysis/task_classes.md（%d 类）与 task_classes.json' % len(rows))
    from collections import Counter
    cnt = Counter(r['run'] for r in rows)
    print('run 方法去重后 %d 个；重复最多的：%s' % (len(cnt), cnt.most_common(4)))
    return 0
if __name__ == '__main__':
    raise SystemExit(main())
