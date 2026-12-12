# -*- coding: utf-8 -*-
"""L2 收尾：8 个静态注册调用点，哪些真的被执行？表 0x40A09008 有没有被代码直接写？

三件事：
  A) 静态：镜像里字面量 0x40A09008（服务表）/ 0x40308198（注册表描述符）出现在哪；
  B) 动态：在 P-cold 全程挂钩 8 个 BL 调用点 + 8 个所属函数起点 + API 入口，数命中；
  C) 结论数据：4 个未执行的调用点，是「函数没进」还是「进了但分支跳过」。
用法：py _analysis/m22_l2_who_runs.py
"""
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, ROOT)

import profiles
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_PC

BASE = 0x02000000
IMG = os.path.join(HERE, "p0_image.bin")
API = 0x02135628
TABLE = 0x40A09008
DESC = 0x40308198
CALLS = (0x0213B8F8, 0x02140B2C, 0x02140DEC, 0x02140E08,
         0x02141828, 0x02141894, 0x02143A48, 0x02143AEC)
FUNCS = (0x0213B88C, 0x02140B1C, 0x02140BC0, 0x021417AC,
         0x0214188C, 0x021438DC, 0x02143AA4)


def lit_scan(img):
    print("== A) 字面量扫描 ==")
    for name, val in (("服务表 0x%08X" % TABLE, TABLE), ("注册表描述符 0x%08X" % DESC, DESC)):
        hits = [BASE + off for off in range(0, len(img) - 3, 4)
                if int.from_bytes(img[off:off + 4], "little") == val]
        print("  %-28s 出现 %d 次%s" % (name, len(hits),
              ("：" + ", ".join("0x%08X" % h for h in hits[:12])) if hits else "（镜像里没有这个字面量）"))


def main():
    img = open(IMG, "rb").read()
    lit_scan(img)
    cpu, prof = profiles.build("P-cold")
    uc = cpu.mu
    counts = {}
    def mk(key):
        def cb(uc, address, size, user):
            counts[key] = counts.get(key, 0) + 1
        return cb
    for a in CALLS:
        uc.hook_add(UC_HOOK_CODE, mk(("call", a)), begin=a, end=a)
    for a in FUNCS:
        uc.hook_add(UC_HOOK_CODE, mk(("func", a)), begin=a, end=a)
    uc.hook_add(UC_HOOK_CODE, mk(("api", API)), begin=API, end=API)

    target = cpu.ins + int(prof["ins"])
    entry = profiles.RESET_ENTRY
    guard = 0
    while cpu.ins < target:
        guard += 1
        if guard > 64:
            break
        cpu._stop_reason = ""
        cpu.run(entry=entry, max_ins=target)
        entry = uc.reg_read(UC_ARM_REG_PC)
        if cpu._stop_reason in ("uc-error", "strict-unknown-access",
                                "strict-noexec", "max-instructions", "guard"):
            break
        if cpu._stop_reason == "idle-wfi":
            break
    print("\n== B) 动态命中（跑到 %d 条 / %s）==" % (cpu.ins, cpu._stop_reason))
    print("  API 0x%08X 被进入 %d 次" % (API, counts.get(("api", API), 0)))
    print("  调用点：")
    for a in CALLS:
        print("    0x%08X  %s" % (a, ("命中 %d 次" % counts[("call", a)]) if ("call", a) in counts else "**未执行**"))
    print("  函数起点：")
    for a in FUNCS:
        print("    0x%08X  %s" % (a, ("进入 %d 次" % counts[("func", a)]) if ("func", a) in counts else "**未进入**"))
    print("\n== C) 判定 ==")
    exec_calls = [a for a in CALLS if ("call", a) in counts]
    print("  8 个静态调用点里执行了 %d 个：" % len(exec_calls) + ", ".join("0x%08X" % a for a in exec_calls))
    for a in CALLS:
        if ("call", a) not in counts:
            # 找所属函数
            owner = None
            for f in sorted(FUNCS, reverse=True):
                if f <= a:
                    owner = f
                    break
            entered = ("func", owner) in counts if owner else False
            print("  未执行 0x%08X：所属函数 0x%08X %s" %
                  (a, owner or 0, "已进入（分支跳过）" if entered else "未进入"))


main()
