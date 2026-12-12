# -*- coding: utf-8 -*-
import io
doc = 'docs/PENTAX-K3II-自主推进-2026-12-13.md'
txt = io.open(doc, encoding='utf-8').read()
assert len(txt) > 10000
add = io.open('_analysis/_sec5.md', encoding='utf-8').read()
out = txt.rstrip('\n') + add
io.open(doc, 'w', encoding='utf-8', newline='\n').write(out)
print('ok', len(out))