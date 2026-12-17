#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""run_demo：一条命令看完模拟器能做什么。

用法（项目解释器 = 系统 Python 3.13；见 README）：
    python run_demo.py             # 基线启动 + 按键探针 + 屏幕探针
    python run_demo.py --fast      # 只跑基线启动
    python run_demo.py --screen    # 基线启动 + 屏幕探针（旁路：直调层上传函数）
    python run_demo.py --bringup   # 显示全程：固件自己的 API 上电 -> 上传 -> 出帧（需检查点）

它做四件事：
  1) 从复位跑 A9 到冻结基线（3,539,094 条 / idle-wfi / 控制台 Root）；
  2) 跑按键探针（固件自己的折叠代码 + 矩阵采样）；
  3) 跑屏幕探针：`--screen` 走旁路、`--bringup` 走固件自己的 API 链；
  4) 打印一张「能做什么 / 不能做什么」的对照表。
"""

import argparse
import pathlib
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")   # 管道/重定向时也输出 UTF-8（verify_evening 按 UTF-8 读）

ROOT = pathlib.Path(__file__).resolve().parent
IMAGE = ROOT / "_analysis" / "p0_image.bin"
CKPT = ROOT / "_checkpoints" / "boot.k3s"
PNG = ROOT / "_analysis" / "dpu_frame.png"
PNG_BRINGUP = ROOT / "_analysis" / "frame_bringup.png"


def boot_baseline():
    from k3ii.engine.cpu import Cpu
    img = IMAGE.read_bytes()
    cpu = Cpu(img, mode="strict", with_devices=True)
    cpu.timer_enable = True
    cpu._stop_reason = ""
    cpu.run(entry=0x02000200, max_ins=3_600_000)
    text = ""
    for d in cpu.router.devices:
        if hasattr(d, "get_text"):
            text = d.get_text()
            break
    print("  [启动] 指令数        : %d" % cpu.ins)
    print("  [启动] 定时器 tick   : %d" % cpu.timer_ticks)
    print("  [启动] 停机原因      : %s" % (cpu._stop_reason or "max-instructions"))
    print("  [启动] 控制台输出    : %r" % text[:40])
    print("  [启动] 设备数        : %d" % len(cpu.router.devices))
    return cpu


def run_keys():
    try:
        from k3ii.cli.keys import main as keys_main
    except Exception as e:
        print("  [按键] 模块导入失败: %s" % e)
        return
    keys_main([])


def run_screen(cpu):
    """旁路：把一帧合成描述块交给固件自己的层上传函数 0x024F4D14。"""
    from k3ii.host.display import DisplayProbe
    probe = DisplayProbe(cpu)
    r = probe.push(4, 2)
    probe.dpu.finalize()
    print("  [屏幕] 调用固件上传函数 0x024F4D14 : 返回=%s，执行 %d 条（不计入基线）"
          % (r["returned"], r["instructions"]))
    print("  [屏幕] 提交寄存器 0x2080001C       : 0x%08X（期望 0x%08X）"
          % (r["commit"], r["commit_expected"]))
    print("  [屏幕] 层窗口上传写                : %d 条，字节展开写 %d 条，帧 %d 个"
          % (r["hits"], r["expand_writes"], r["frames"]))
    if not r["frames"]:
        print("  [屏幕] 没捕获到帧，跳过导图")
        return
    w, h = probe.render_png(PNG, 0, scale=4)
    print("  [屏幕] 已导出调试图                : %s（%d x %d，灰度）"
          % (PNG.relative_to(ROOT), w, h))
    print("  [屏幕] 注意：窗口语义未定，这是可视化调试图，不是屏幕截图")


def run_bringup():
    """全程：固件自己的 API 上电 -> 上传 -> 提交 -> 捕获一帧。"""
    from k3ii.engine import snapshot as S
    from k3ii.host.display_bringup import DisplayBringup

    cpu, _ = S.restore(IMAGE.read_bytes(), S.read(CKPT), mode="strict", with_devices=True)
    cpu.timer_enable = True
    cpu.resume(cpu.ins + 200_000)
    print('  [上电] 从检查点续跑一小段：ins=%d（历史含 1.14e9 条）' % cpu.ins)
    probe = DisplayBringup(cpu)
    res = probe.bring_up()
    if not res["ok"]:
        print("  [上电] 未到达显示任务的 pump：%s" % res.get("reason"))
        return False
    steps = res["steps"]
    labels = (("init", "init (api 0x024B6FE8)"), ("claim1", "claim (api 0x024B73BC)"),
              ("setmode", "setmode (0x024F320C, flag=1)"), ("claim2", "claim 2"),
              ("setlayers", "setlayers (api 0x024B72B4)"),
              ("upload", "drv_upload (0x024F41A8)"))
    for key, label in labels:
        v = steps.get(key)
        shown = ("0x%08X" % v) if v is not None else "（未回到返回桩，以内核状态为准）"
        print("  [上电] %-32s: %s" % (label, shown))
    print("  [上电] 状态块 +0x0C / 能力          : %s / %s"
          % (res["state"][3], res["capacity"]))
    print("  [上电] 提交 / 帧 / 上传写           : %s / %s / %s"
          % (res["commits"], res["frames"], res["upload_writes"]))
    if not res["frames"]:
        print("  [上电] 没捕获到帧")
        return False
    w, h = probe.render_png(PNG_BRINGUP, 0, scale=2)
    print("  [上电] 已导出调试图                 : %s（%d x %d，灰度）"
          % (PNG_BRINGUP.relative_to(ROOT), w, h))
    print("  [上电] 注意：窗口语义未定；这是「固件自己上传的一帧」的可视化，不是屏幕截图")
    return True


def run_core2(cpu, mmu="strict", fatal_exec=False, svc_mode="direct"):
    """第二核按固件自己的协议启动（入口 0x02000200），打印里程碑与 16 KiB 拷贝校验。"""
    from k3ii.host import core2boot

    result = core2boot.boot(cpu, mmu=mmu, fatal_exec=fatal_exec, svc_mode=svc_mode)
    for line in core2boot.describe(result):
        print("  " + line)
    if result.get("copy_equal"):
        print("  结论：按协议启动 → 装载链跑通（init 表 10 项）→ 16 KiB 拷贝字节全等")
        if result.get("mmu") == "off":
            print("  **诊断模式**：已跳过第 16,480 条的 SCTLR 写（MMU 不开），第二核因此越过 418,334 那条路径继续跑")
            print("  （实测 2,000,000 条、零非 SVC 异常、走通 thunk -> 0x3C -> 0x40 -> 代码 SRAM）。")
            print("  这不是真机语义（真机 MMU 是开的），只用于定位与对照。")
        else:
            print("        卡点（E37–E39；2026-12-14 E53；2026-12-15 E54 更正）：第 16,480 条固件自己打开 MMU（SCTLR=0x00C5127F，")
            print("        TTBR=0x40000000）；页表 0x0-0xFFFFF 的段描述符 0x912 = dom8(client) + AP=2(用户只读/特权读写) + XN=1。")
            print("        第 418,334 条在 User 模式调 0x3C：取指被 **XN=1** 拒绝（AP=2 不挡 User 取指；模拟器与真机一致）；")
            print("        **唯一阻塞是 XN=1**，真机同样因 XN=1 fault。想看它越过这条路径继续跑，用 --core2-diag（诊断模式，非真机语义）。")
            if svc_mode == "firmware":
                print("        注：本模式在 0x020B4D48 运行期清了页表 XN 位（E52 的宿主辅助；E54：只改 XN，AP 仍为 2，不涉及 AP），")
                print("        因此 0x3C 在 User 模式下也能取指（E53 实测；真机同样允许 AP=2+XN=0 的 User 取指），**不会再出现 418,334 那个 pabt**。")
        print("        注：v15.0 曾写的「ITCM 开头 0x00100000-0x001027FF 无装载来源」已被推翻 —— 那块是零初始化栈区，")
        print("            全镜像只有 1 张装载表、A9 跑满 3,539,094 条对它 0 写 0 读（_analysis/m25_loader_report.md）。")
    else:
        print("  注意：16 KiB 拷贝校验不相等，需重新核对")
    return result


def main(argv=None):
    ap = argparse.ArgumentParser(prog="run_demo")
    ap.add_argument("--fast", action="store_true", help="只跑基线启动")
    ap.add_argument("--screen", action="store_true", help="基线启动 + 屏幕旁路探针（出 PNG）")
    ap.add_argument("--bringup", action="store_true",
                    help="基线启动 + 显示全程上电（需 _checkpoints/boot.k3s）")
    ap.add_argument("--core2", action="store_true",
                    help="基线启动 + 第二核按固件协议启动（入口 0x02000200，不需要检查点）")
    ap.add_argument("--core2-diag", action="store_true",
                    help="同上，但用**诊断模式**：跳过第二核第 16,480 条的 SCTLR 写（MMU 不开），"
                         "看它越过 418,334 那条路径继续跑（非真机语义，仅供定位）")
    ap.add_argument("--core2-fatal", action="store_true",
                    help="严格模式 + **真的执行固件的致命处理器**：把 pabt 按 ARM 语义投递到"
                         "第二核自己的向量（0x0C -> 0x3764），并捕获它打印的原文（E48）。"
                         "含两处显式标注的宿主辅助（运行期清页表 XN 位——只改 XN、AP 仍为 2，不涉及 AP；补 UART ready），镜像零改动")
    ap.add_argument("--core2-svc-fw", action="store_true",
                    help="严格模式 + **SVC 走固件自己的向量**（0x08 -> 0x377C，E52）："
                         "含两处显式标注的宿主辅助（运行期清 XN——只改 XN、AP 仍为 2，不涉及 AP；补 CP15 c7 维护完成语义）。"
                         "里程碑与直投一致；默认 --core2 仍是直投")
    args = ap.parse_args(argv)

    if not IMAGE.exists():
        print("缺少镜像 %s" % IMAGE)
        print("提示：镜像不进 git（.gitignore 排除 *.bin），需自行放回该路径。")
        return 2

    if args.bringup and not CKPT.exists():
        print("缺少检查点 %s" % CKPT)
        print("提示：检查点不进 git。生成方法见 README「检查点」一节（P-tick 跑到稳态后 save）。")
        print("      没有检查点时请改用 --screen（旁路探针，可在全新启动上跑）。")
        return 3

    print("=== 1. A9 冻结点启动 ===")
    cpu = boot_baseline()

    if args.core2 or args.core2_diag or args.core2_fatal or args.core2_svc_fw:
        print("")
        print("=== 2. 第二核按固件自己的协议启动（入口 0x02000200）%s ==="
              % ("【诊断模式：MMU 不开】" if args.core2_diag
                 else ("【严格模式 + 执行固件致命处理器】" if args.core2_fatal
                       else ("【严格模式 + SVC 走固件向量】" if args.core2_svc_fw else ""))))
        run_core2(cpu, mmu="off" if args.core2_diag else "strict",
                  fatal_exec=args.core2_fatal,
                  svc_mode="firmware" if args.core2_svc_fw else "direct")
    elif args.bringup:
        print("")
        print("=== 2. 显示全程：固件自己的 API 上电 -> 上传 -> 出帧 ===")
        run_bringup()
    elif args.screen:
        print("")
        print("=== 2. 屏幕旁路探针（直调层上传函数，零固件补丁）===")
        run_screen(cpu)
    elif not args.fast:
        print("")
        print("=== 2. 按键探针（固件自己的折叠/采样代码）===")
        run_keys()
        print("")
        print("=== 3. 屏幕旁路探针（直调层上传函数，零固件补丁）===")
        run_screen(cpu)

    print("")
    print("=== 能力对照 ===")
    print("  能 : 固件从复位跑到稳态；内核调度/等待/事件机制已验证正确")
    print("  能 : 按键的折叠代码由固件自己执行（零固件补丁）")
    print("  能 : 显示链路（驱动 -> 显示控制器 -> 帧捕获）已闭合，可导出调试图")
    print("  能 : 显示驱动可被固件自己的 API 完整上电，并提交一帧（--bringup）")
    print("  不能: 屏显的自然帧 —— 帧内容来自 UI/取景管线，该管线在本固件状态下未被调度")
    print("  不能: 按键采样位于 C-Core，自然启动跑不到（靠 host 探针驱动）")
    print("  能 : 第二核按固件自己的协议从复位向量 0x02000200 启动（600,000 条、16 KiB 拷贝字节全等）")
    print("  不能: 第二核调 0x0100F3A8->b 0x3C 会 prefetch abort —— 段描述符 XN=1（模拟器与真机唯一阻塞；E54：AP=2 是用户只读、不挡取指）；")
    print("        诊断模式 --core2-diag 可越过该路径继续跑（非真机语义）")
    print("  能 : --core2-fatal 时，固件的致命处理器**真的执行**并打印它自己的原文（E48：")
    print("        'C Core Prefech Abort before PC-%08X!' + b .；含两处显式标注的宿主辅助）")
    print("  能 : --core2-svc-fw 时，SVC 走固件自己的向量 0x08 -> 0x377C（E52：里程碑与直投一致；"
          "含两处显式标注的宿主辅助，cache 维护时序未建模）")
    print("  已核: ITCM 开头 0x00100000-0x001027FF 是零初始化栈区，全镜像无装载者、A9 全线 0 写 0 读（旧的\"缺来源\"已推翻）")
    print("  不能: 116 个服务槽的登记者不在这份镜像里（注册 API 只有 8 处调用点，启动期只执行 4 处）")
    print("")
    print("详见 docs/PENTAX-K3II-缺失项总表-2026-12-05.md 与 docs/PENTAX-K3II-方向评估-v9.0-2026-12-06.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
