import re
p='_analysis/s1b_vt2.py'
s=open(p,encoding='utf-8').read()
old="""    if 2 <= len(t) <= 63 and re.fullmatch(r\"[A-Za-z_][A-Za-z0-9_]*\", t):
        return t
    return None"""
new="""    m = re.fullmatch(r\"(\\d{1,2})([A-Za-z_][A-Za-z0-9_]*)\", t)
    if m and int(m.group(1)) == len(m.group(2)):
        return m.group(2)
    if 2 <= len(t) <= 63 and re.fullmatch(r\"[A-Za-z_][A-Za-z0-9_]*\", t):
        return t
    return None"""
assert old in s, 'anchor not found'
open(p,'w',encoding='utf-8').write(s.replace(old,new))
print('patched')