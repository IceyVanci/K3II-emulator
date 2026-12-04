import json
path="k3ii/board/k3ii.json"
d=json.load(open(path,encoding="utf-8"))
NEW=[
 {"driver":"shadow","name":"blkffde","base":"0xFFDE0000","size":"0x10000",
  "status":"SHADOW_ONLY",
  "unknowns":["由驱动代码页 0x02131000 的字面量池发现，当前未映射","0xFFDExxxx 属于 A9 私有区之外，具体外设未明"],
  "nextValidation":"接上后重跑条件字注入实验，看驱动是否继续往后走",
  "producerPcs":[],"consumerPcs":[],"producerPcCount":0,"consumerPcCount":0,
  "evidence":"驱动执行路径（页 0x02131000）的字面量池含 0xFFDE0000，见 _analysis/aa1_objchain.txt"},
 {"driver":"shadow","name":"blkffe7","base":"0xFFE70000","size":"0x10000",
  "status":"SHADOW_ONLY",
  "unknowns":["由驱动代码页 0x02131000 的字面量池发现，当前未映射","与 0xFFDE/0xFFEE 两块相邻散布，疑似同一外设族"],
  "nextValidation":"接上后重跑条件字注入实验，记录实际访问偏移",
  "producerPcs":[],"consumerPcs":[],"producerPcCount":0,"consumerPcCount":0,
  "evidence":"字面量池含 0xFFE70000，见 _analysis/aa1_objchain.txt"},
 {"driver":"shadow","name":"blkffee","base":"0xFFEE0000","size":"0x10000",
  "status":"SHADOW_ONLY",
  "unknowns":["由驱动代码页 0x02131000 的字面量池发现，当前未映射","紧邻 0xFFF00000 起始的 A9 私有区下沿"],
  "nextValidation":"接上后重跑条件字注入实验，记录实际访问偏移",
  "producerPcs":[],"consumerPcs":[],"producerPcCount":0,"consumerPcCount":0,
  "evidence":"字面量池含 0xFFEE0000，见 _analysis/aa1_objchain.txt"},
]
existing={int(e["base"],0) for e in d["devices"]}
for e in NEW:
    if int(e["base"],0) in existing:
        print("skip", e["name"]); continue
    d["devices"].append(e)
open(path,"w",encoding="utf-8",newline="\n").write(json.dumps(d,ensure_ascii=False,indent=2)+"\n")
print("devices ->", len(d["devices"]))
