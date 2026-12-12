# -*- coding: utf-8 -*-
import io
doc = 'docs/PENTAX-K3II-自主长程计划-v14.0-2026-12-13.md'
txt = io.open(doc, encoding='utf-8').read()
assert len(txt) > 5000
add = io.open('_analysis/_v14_progress.md', encoding='utf-8').read()
out = txt.rstrip('\n') + add
io.open(doc, 'w', encoding='utf-8', newline='\n').write(out)
print('ok', len(out))