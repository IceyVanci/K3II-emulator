# -*- coding: utf-8 -*-
import io
p = 'tests/test_second_core_protocol.py'
txt = io.open(p, encoding='utf-8').read()
assert len(txt) > 2000
old = '    cs = pytest.importorskip("capstone").Cs(CS_ARCH_ARM, CS_MODE_ARM)'
new = '    cs = pytest.importorskip("capstone").Cs(CS_ARCH_ARM, CS_MODE_ARM)\n    cs.skipdata = True          # 遇到数据要跳过去，否则线性反汇编会提前停
assert old in txt, 'pattern not found'
io.open(p, 'w', encoding='utf-8', newline='\n').write(txt.replace(old, new))
print('patched')