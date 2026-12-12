# -*- coding: utf-8 -*-
import io
doc = 'docs/PENTAX-K3II-自主推进-2026-12-13.md'
txt = io.open(doc, encoding='utf-8').read()
assert len(txt) > 5000
add = io.open('_analysis/_sec4_add.md', encoding='utf-8').read()
key = '⇒ **P1 仍未结案'
i = txt.find(key)
assert i > 0, 'anchor not found'
# 从锚点到文件末尾（§4.2 是最后一节）
out = txt[:i] + add.rstrip('\n') + '\n'
io.open(doc, 'w', encoding='utf-8', newline='\n').write(out)
print('ok', len(out))