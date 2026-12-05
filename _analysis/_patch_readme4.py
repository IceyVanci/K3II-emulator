import io, sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
p = 'README.md'
ls = io.open(p, encoding='utf-8').read().split(chr(10))
idx = None
for i, ln in enumerate(ls):
    if '缺的是那个从未被调度的服务层' in ln:
        idx = i; break
assert idx is not None, '锚点没找到'
ls[idx] = '>     在**任务上下文**里调用则返回 0，并把上传能力写成 1280×720（host 探针拿不到锁，一律 -5）。'
ls.insert(idx + 1, '>     门禁链现已逐级定位到第 4 级：④ 模块状态 `0x4041E878+0x0C` 恒为 0（只有显示服务会写它）——见总表 §2.7.4。')
io.open(p, 'w', encoding='utf-8', newline='').write(chr(10).join(ls))
print('README 行数 %d' % len(ls))
