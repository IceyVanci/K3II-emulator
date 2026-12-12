# -*- coding: utf-8 -*-
import io
p = 'tests/test_ui_layout.py'
txt = io.open(p, encoding='utf-8').read()
assert len(txt) > 500
add = io.open('_analysis/_add_layout_test.py', encoding='utf-8').read()
if 'test_format_status_shows_firmware_tick_field' not in txt:
    io.open(p, 'w', encoding='utf-8', newline='\n').write(txt.rstrip('\n') + add)
    print('appended')
else:
    print('exists')