# -*- coding: utf-8 -*-
import io
p = 'tests/test_ui_screen.py'
txt = io.open(p, encoding='utf-8').read()
assert len(txt) > 1000
add = io.open('_analysis/_add_caption_test.py', encoding='utf-8').read()
if 'test_each_source_carries_a_honesty_caption' not in txt:
    io.open(p, 'w', encoding='utf-8', newline='\n').write(txt.rstrip('\n') + add)
    print('appended')
else:
    print('exists')