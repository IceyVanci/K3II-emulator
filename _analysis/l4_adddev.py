
import json
path="k3ii/board/k3ii.json"
d=json.load(open(path,encoding="utf-8"))
NEW=[
 {"driver":"shadow","name":"blkc3000","base":"0xC3000000","size":"0x10000",
  "status":"SHADOW_ONLY",
  "unknowns":["IRQ 104/105/106/107 的处理函数（pc=0x0261BE20）分别读 +0x004/+0x80C/+0x1110/+0x1210",
              "块内按 0x800/0x1000/0x1200 分段，疑似每通道一组寄存器，语义未明"],
  "nextValidation":"把本块接上后重跑 IRQ 104..107，看处理函数是否走完并把事件投递给 EMTsk",
  "producerPcs":[],"consumerPcs":[],
  "producerPcCount":0,"consumerPcCount":0,
  "evidence":"注入 irq104/105/106/107 后分别在 0x0261BE20 读到 0xC3000004/0xC300080C/0xC3001110/0xC3001210，严格模式 strict-unknown-access"},
 {"driver":"shadow","name":"blk3002","base":"0x30020000","size":"0x1000",
  "status":"SHADOW_ONLY",
  "unknowns":["IRQ 143/144/148 的处理函数（pc=0x029784B8）分别读 +0x014/+0x024/+0x064",
              "与 0x3001xxxx 一族相邻，是否同一外设的不同窗口未确认"],
  "nextValidation":"接上本块后重跑 IRQ 143/144/148，确认处理函数是否走完",
  "producerPcs":[],"consumerPcs":[],
  "producerPcCount":0,"consumerPcCount":0,
  "evidence":"注入 irq143/144/148 后 0x029784B8 读 0x30020014/0x30020024/0x30020064，严格模式 strict-unknown-access"},
 {"driver":"shadow","name":"blkd0010","base":"0xD0010000","size":"0x1000",
  "status":"SHADOW_ONLY",
  "unknowns":["IRQ 194 的处理函数（pc=0x024FC658）读 +0x034",
              "与 0xD0000/0xD0001/0xD0002 相邻，是否同属引脚/GPIO 组未确认"],
  "nextValidation":"接上本块后重跑 IRQ 194，确认处理函数是否走完",
  "producerPcs":[],"consumerPcs":[],
  "producerPcCount":0,"consumerPcCount":0,
  "evidence":"注入 irq194 后 0x024FC658 读 0xD0010034，严格模式 strict-unknown-access"},
]
existing={int(e["base"],0) for e in d["devices"]}
for e in NEW:
    if int(e["base"],0) in existing:
        print("已存在，跳过", e["name"]); continue
    d["devices"].append(e)
open(path,"w",encoding="utf-8",newline="\n").write(json.dumps(d,ensure_ascii=False,indent=2)+"\n")
print("设备总数 ->", len(d["devices"]))
for e in d["devices"][-3:]:
    print("  ", e["name"], e["base"], e["size"])
