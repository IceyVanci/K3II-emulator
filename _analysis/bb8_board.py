
import json
d=json.load(open('k3ii/board/k3ii.json',encoding='utf-8'))
print("%-14s %-12s %-10s %-10s"%("driver","base","size","status"))
for e in d['devices']:
    print("%-14s 0x%08X 0x%08X %-10s"%(e['driver'],int(e['base'],16),int(e['size'],16),e['status']))
print("")
print("ram:",[(x.get('name'),x.get('base'),x.get('size')) for x in d['ram']])
