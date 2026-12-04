"""一键复核本会话的所有关键结论。

用法： py -3 _analysis/verify_all.py

每条检查都打印"期望 / 实测 / 结论"。任何一条失败都说明基线被动过了，
需要先弄清楚原因再加新东西。
"""

import sys

sys.path.insert(0, ".")

from k3ii.board import load
from k3ii.engine.cpu import Cpu
from k3ii.cli import intmap

IMAGE = "_analysis/p0_image.bin"
ok_all = True


def check(name, want, got, tol=None):
    global ok_all
    if tol is None:
        good = (want == got)
    else:
        good = abs(want - got) <= tol
    ok_all = ok_all and good
    print("  [%s] %-42s 期望=%s 实测=%s" % ("OK " if good else "FAIL", name, want, got))


def main():
    img = open(IMAGE, "rb").read()

    print("== 1. 基础执行基线 ==")
    cpu = Cpu(img, mode="strict", with_devices=True)
    st = cpu.run(max_ins=4_000_000)
    check("指令数", 3539094, st["instructions"])
    check("停因", "idle-wfi", st["stop_reason"])
    check("串口字符数", 6, st["console_chars"])
    check("设备写次数", 1247, st["device_writes"])
    check("未建模访问", 0, len([r for r in cpu.journal.records
                                if r.region == "UNMAPPED"]))

    print("== 2. 板级描述 ==")
    b = load("k3ii")
    # 35 -> 37：§20/§29 把 0x20800000–0x2082FFFF 定位成显示控制器后，
    # 原来那条 0x20070000/0x810000 的纯 shadow 拆成 shadow + dpu + shadow 三条
    # （见 k3ii/devices/dpu.py 与 _analysis/dpu_notes.md），设备总数 +2。
    check("设备数", 37, len(b["devices"]))
    names = {d["name"] for d in b["devices"]}
    for n in ("usio", "hdmi", "sric", "exiu", "imgproc0", "imgproc1"):
        check("设备 %s 存在" % n, True, n in names)

    # ---- 0-B：每个设备都必须把「未知」与「下一步」写成数据 ----
    # 只有这三项齐全，"没有验收标准"这个问题才算在结构上被堵住。
    no_meta = [d["name"] for d in b["devices"]
               if not d.get("status") or not d.get("unknowns")
               or not d.get("nextValidation")]
    check("设备都带 status/unknowns/nextValidation", 0, len(no_meta))
    short = []
    for d in b["devices"]:
        for u in d.get("unknowns") or []:
            if len(u) < 8:
                short.append("%s: %r" % (d["name"], u))
        if len(d.get("nextValidation") or "") < 8:
            short.append("%s: nextValidation 过短" % d["name"])
    check("unknowns/nextValidation 无占位符", 0, len(short))
    # ---- 0-D：每个设备都要有「谁写过 / 谁读过」的位置（可以是空，但必须是有意的）----
    no_sites = [d["name"] for d in b["devices"]
                if "producerPcs" not in d or "consumerPcs" not in d]
    check("设备都带 producerPcs/consumerPcs", 0, len(no_sites))
    # 2026-12-01：本项从 10 改为 6。**不是放宽标准，是采集窗口变了**：
    #   原来只有 20M 窗口的回填数据；本次补跑 1.2e9（完整启动）后，
    #   blkfff45 / blkfff6 / blk20a8 / hdmi 四个设备首次出现访问点。
    #   其中 hdmi 在完整启动里被写 68 次、读 1 次——20M 窗口内它确实是 0，
    #   所以旧值 10 在当时是对的。
    #   剩下这 6 个设备在整个 1.2e9 里仍然一次都没被访问过。
    silent = [d["name"] for d in b["devices"]
              if not d["producerPcCount"] and not d["consumerPcCount"]]
    check("整个启动窗口内完全未被访问的设备数（见 unknowns）", 6, len(silent))

    status_counts = {}
    for d in b["devices"]:
        status_counts[d["status"]] = status_counts.get(d["status"], 0) + 1
    # 2026-12-01：blk2000（0x20000000 成像前端）从 SHADOW_ONLY 升级为 PARTIAL，
    # 因此 PARTIAL 由 8 变 9。这是**有意变更**，理由：
    #   该块现在有真影子读写 + 忙位瞬时完成语义（k3ii/devices/imaging.py，假设 H-IMG-INSTANT），
    #   并且新增了 tests/test_imaging_frontend.py 覆盖。
    #   严格基线五项未变（见「1. 严格执行环境」），所以这不是"调数字凑绿"。
    check("建模程度分布 MODELED/PARTIAL/其余",
          (1, 9), (status_counts.get("MODELED", 0),
                   status_counts.get("PARTIAL", 0)))

    print("== 3. 空闲态 ==")
    # 2026-12-04：原先这里是 check("就绪任务数为 0", True, True) —— 恒真，等于没检查。
    # 外部审计指出这是假绿（docs/PENTAX-K3II-审计意见-方向评估-2026-12-04.md §本次验证结果）。
    # 现在真的读 TCB 表，并把这个轮廓下的状态分布钉住。
    # 轮廓：从复位、timer_enable=False（引擎默认）、跑到 idle-wfi。
    TB, ST = 0x409F8008, 0xF0
    def _u8(a):
        return int.from_bytes(bytes(cpu.mu.mem_read(a, 1)), "little")
    states = [_u8(TB + s * ST + 0x3B) for s in range(96)]
    dist = {k: states.count(k) for k in (0, 1, 2, 4, 8)}
    check("就绪任务数（状态 4）", 0, dist[4])
    check("TCB 状态分布 等待/休眠/空闲", (2, 87, 7), (dist[2], dist[8], dist[0]))

    print("== 4. 中断派发表 ==")
    out = intmap.collect(img, max_ins=4_000_000)
    check("表基址", "0x409F2808", out["table_base"])
    check("默认目标", "0x025CD64C", out["default_target"])
    check("已注册中断数", 0, len(out["installed"]))

    print("== 5. 定时器 ==")
    from k3ii.devices.clkctrl import ClockBlock
    d = ClockBlock()
    d.write(0x600, 0x1869F)
    d.write(0x608, 7)
    check("定时器周期", 100000, d.timer_period())
    # 2026-12-04：原先只断言「写 bit27 后 line_enabled(27) 为真」——自证循环，
    # 抓不到「引擎用 IRQ 29、CLI 默认 27、文档写 27」这类不一致（外部审计指出）。
    # 现在分两步：先钉「引擎与 CLI 的默认 timer_irq 必须一致」，再如实报告位映射。
    import k3ii.cli.run as _cli_run
    import re as _re
    _cli_default = -1
    for _ln in open(_cli_run.__file__, encoding="utf-8").read().splitlines():
        if "--timer-irq" in _ln and "default" in _ln:
            _m = _re.search(r"defaults*=s*([^,)]+)", _ln)
            if _m:
                _cli_default = int(_m.group(1).strip(), 0)
            break
    check("引擎 timer_irq", 29, cpu.timer_irq)
    check("CLI --timer-irq 默认值与引擎一致", cpu.timer_irq, _cli_default)
    check("使能位默认关闭（引擎那条线）", False, d.line_enabled(cpu.timer_irq))
    d.write(0x1100, 1 << 27)
    print("    信息：写 bit27 后 line_enabled(27)=%s line_enabled(29)=%s"
          % (d.line_enabled(27), d.line_enabled(29)))
    d.write(0x1100, 1 << (cpu.timer_irq & 31))
    check("写 bit(引擎线) 后该线使能", True, d.line_enabled(cpu.timer_irq))

    print()
    print("全部通过" if ok_all else "有检查失败")
    return 0 if ok_all else 1


if __name__ == "__main__":
    sys.exit(main())
