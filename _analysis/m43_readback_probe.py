# -*- coding: utf-8 -*-
"""m43：m42 两条「未实测」的只读回读探针（2026-12-16 02:2x）。

(1) 旧 SCTLR 值：在 0x020B4D2C（mrc 之后第一条 orr）读 r1 → 实际的「读旧 SCTLR」值（m42 只是算术反推 0x00C50078）。
(2) pabt 入口 SPSR：fatal_exec 投递后，在 0x3764（handler 第一条 mov r0,lr）读 SPSR（m42 只有代码核对）。
同时读 0x020B4D44 的 r1（即将写入的 SCTLR=0x00C5127F）与 0x020B4D48 的 C1_C0_2 回读。
用法：& $PY _analysis/m43_readback_probe.py
"""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from unicorn import UC_HOOK_CODE
from unicorn.arm_const import (UC_ARM_REG_C1_C0_2, UC_ARM_REG_CPSR, UC_ARM_REG_LR,
                               UC_ARM_REG_R1, UC_ARM_REG_SPSR)
from k3ii.engine import secondcore as SC2
from k3ii.engine.cpu import Cpu
from k3ii.host import core2boot

IMAGE = ROOT / "_analysis" / "p0_image.bin"
OUT = ROOT / "_analysis" / "m43_readback_result.json"

OLD_READ = 0x020B4D2C
SCTLR_WRITE = 0x020B4D44
SCTLR_NEXT = 0x020B4D48
PABT_HANDLER = 0x00003764

hits = {"old_r1": [], "new_r1": [], "after_c1": None, "handler": []}


def hook(u, address, size, user):
    if address == OLD_READ and len(hits["old_r1"]) < 3:
        hits["old_r1"].append(u.reg_read(UC_ARM_REG_R1) & 0xFFFFFFFF)
    elif address == SCTLR_WRITE and len(hits["new_r1"]) < 3:
        hits["new_r1"].append(u.reg_read(UC_ARM_REG_R1) & 0xFFFFFFFF)
    elif address == SCTLR_NEXT and hits["after_c1"] is None:
        try:
            hits["after_c1"] = u.reg_read(UC_ARM_REG_C1_C0_2) & 0xFFFFFFFF
        except Exception as exc:
            hits["after_c1"] = "ERR %r" % (exc,)
    elif address == PABT_HANDLER and len(hits["handler"]) < 2:
        hits["handler"].append({
            "cpsr": u.reg_read(UC_ARM_REG_CPSR) & 0xFFFFFFFF,
            "spsr": u.reg_read(UC_ARM_REG_SPSR) & 0xFFFFFFFF,
            "lr": u.reg_read(UC_ARM_REG_LR) & 0xFFFFFFFF,
            "pc": address,
        })


orig = SC2.SecondCore


class Cap(orig):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.uc.hook_add(UC_HOOK_CODE, hook)


SC2.SecondCore = Cap
try:
    cpu = Cpu(IMAGE.read_bytes())
    cpu.timer_enable = False
    res = core2boot.boot(cpu, max_ins=600_000, mmu="strict", fatal_exec=True)
finally:
    SC2.SecondCore = orig

out = {
    "hits": hits,
    "fatal": res.get("fatal"),
    "fatal_exec_entry_cpsr": (res.get("fatal_exec") or {}).get("entry_cpsr"),
}
OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(out, ensure_ascii=False, indent=1))