# -*- coding: utf-8 -*-
import io
p = 'tests/test_second_core_protocol.py'
txt = io.open(p, encoding='utf-8').read()
assert len(txt) > 2000
old = '                target = int(ins.op_str.replace("#", ""), 16)'
new = '                # capstone 的 bl 操作数可能是十进制也可能是 0x… 十六进制，统一按 0 前缀解析\n                target = int(ins.op_str.replace("#", "").strip(), 0)'
assert old in txt, 'pattern not found'
io.open(p, 'w', encoding='utf-8', newline='\n').write(txt.replace(old, new))
print('patched')