# -*- coding: utf-8 -*-
import io
doc = 'docs/PENTAX-K3II-自主推进-2026-12-13.md'
txt = io.open(doc, encoding='utf-8').read()
assert len(txt) > 20000, len(txt)
add = io.open('_analysis/_sec8.md', encoding='utf-8').read()
assert '收尾执行记录' not in txt, 'already appended'
io.open(doc, 'w', encoding='utf-8', newline='\n').write(txt.rstrip('\n') + add)
print('ok', len(txt) + len(add))