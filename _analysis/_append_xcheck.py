# -*- coding: utf-8 -*-
import io
p = 'tests/test_second_core_protocol.py'
txt = io.open(p, encoding='utf-8').read()
assert len(txt) > 2000
add = io.open('_analysis/_xcheck_test.py', encoding='utf-8').read()
if 'test_registration_sites_cross_checked_with_capstone' not in txt:
    io.open(p, 'w', encoding='utf-8', newline='\n').write(txt.rstrip('\n') + add)
    print('appended')
else:
    print('exists')