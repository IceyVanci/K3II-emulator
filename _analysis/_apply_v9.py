import sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, '_analysis')
from doc_append import append_safely
append_safely('docs/PENTAX-K3II-方向评估-v9.0-2026-12-06.md', '_analysis/_snip_v9.md')
import io
p = 'README.md'
txt = io.open(p, encoding='utf-8').read()
old = 'docs/PENTAX-K3II-方向评估-v8.0-2026-12-05.md'
new = 'docs/PENTAX-K3II-方向评估-v9.0-2026-12-06.md'
n = txt.count(old)
txt = txt.replace(old, new)
io.open(p, 'w', encoding='utf-8', newline='').write(txt)
print('README 指针替换 %d 处' % n)
