# -*- coding: utf-8 -*-
"""sram_table.py - 生成报告用的函数清单表 (按调用次数排序 + 按地址前 30)。"""
import sys, json
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
BLOB=0x020DAC60; SRAM=0x01002400
funcs=json.load(open("_analysis/sram_funcs.json",encoding="utf-8"))
pro=[f for f in funcs if f["prologue"]]
print("总候选入口 %d / 带 push-lr 的函数 %d" % (len(funcs), len(pro)))
def alias(a): return 0x01002400 + (a-0x020DAC60)
print("\n=== 按地址: 前 30 个带 push{..lr} 的函数 ===")
print("%-10s %-10s %5s %4s %4s  %s" % ("entry","sram","body","inbl","ext","head"))
for f in sorted(pro, key=lambda x:x["addr"])[:30]:
    print("%-10s %-10s %5d %4d %4d  %s" % ("0x%08X"%f["addr"],"0x%08X"%alias(f["addr"]),f["bodylen"],f["n_callers"],f["n_ext"],f["head"]))
print("\n=== 被调用最多 (in-blob callers) 的 15 个 ===")
for f in sorted(pro, key=lambda x:-x["n_callers"])[:15]:
    print("  0x%08X sram=0x%08X callers=%d ext=%d %s" % (f["addr"],alias(f["addr"]),f["n_callers"],f["n_ext"],f["head"]))
print("\n=== 被镜像外部代码调用最多 (ext) 的 15 个 ===")
for f in sorted(pro, key=lambda x:-x["n_ext"])[:15]:
    print("  0x%08X sram=0x%08X ext=%d %s" % (f["addr"],alias(f["addr"]),f["n_ext"],f["head"]))
print("\n=== 带 push-lr 但既无 in-blob 调用者也无外部调用者 (孤立/虚表成员) ===")
iso=[f for f in pro if f["n_callers"]==0 and f["n_ext"]==0]
print("  数量:", len(iso))
for f in sorted(iso,key=lambda x:x["addr"])[:20]:
    print("    0x%08X sram=0x%08X %s" % (f["addr"],alias(f["addr"]),f["head"]))
print("\n=== 体型最大的 10 个 ===")
for f in sorted(pro,key=lambda x:-x["bodylen"])[:10]:
    print("  0x%08X sram=0x%08X body=%d %s" % (f["addr"],alias(f["addr"]),f["bodylen"],f["head"]))
print("\n=== 各段关系统计 ===")
print("  push-lr 函数平均 body: %.1f B, 中位: %d" % (sum(f["bodylen"] for f in pro)/len(pro), sorted(f["bodylen"] for f in pro)[len(pro)//2]))
print("  全部候选入口数: %d" % len(funcs))
