import io, sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
p = 'README.md'
ls = io.open(p, encoding='utf-8').read().split(chr(10))
bad = [ (i, ln) for i, ln in enumerate(ls) if '万字节' in ln ]
print('含 万字节 的行:', bad)
for i0, ln in bad:
    ls[i0] = ln.replace('（0 万字节，末尾有索引与恢复指引）', '（31 万字节，末尾有索引与恢复指引）')
    ls[i0] = ls[i0].replace('（22 万字节，末尾有索引）', '（31 万字节，末尾有索引与恢复指引）')
io.open(p, 'w', encoding='utf-8', newline='').write(chr(10).join(ls))
print('--- 14..40 ---')
for i in range(13, 41):
    print('%2d %s' % (i+1, ls[i]))
