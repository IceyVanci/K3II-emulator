#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""run_ui：打开虚拟界面窗口（A 阶段的交付入口）。

用法（项目解释器 = 系统 Python 3.13；见 README）：
    python run_ui.py                 # 有检查点就用检查点（能抓固件帧）
    python run_ui.py --cold          # 强制冷启动（只有状态面板）
    python run_ui.py --no-capture    # 启动时不自动抓帧
    python run_ui.py --fwtext        # 屏幕区用**固件自己的字库渲染器**画状态（B2 档）
    python run_ui.py --camera        # 一条命令看虚拟相机（= --body --fwmenu）
    python run_ui.py --realscreen    # 手册示意屏（路线 A）：四屏 + Playback 组 + 宿主演示菜单 P2（5 类 14 页签只读目录 + 可调 Image Capture Settings 子菜单）；v34 起 13 键 2 行（7+6）；v23 常驻按键说明 + 独立虚拟前/后拨轮 + 16 项/5 组参数台（宿主演示）
    python run_ui.py --realscreen --float-monitor   # v24.0：另开独立『浮动屏幕（宿主镜像）』窗（1×/2×、Pin、抓一帧；镜像主窗示意屏，非固件画面）
    python run_ui.py --realscreen --body-window     # v24.0：另开独立『机身窗』（三面矢量机体 + 屏/肩屏宿主镜像 + dark/studio 主题；点击仅映射 MENU/AF/S1）
    python run_ui.py --realscreen --controls-window # v25.0：另开独立『控制窗』（模式拨盘 8 模式 + 对焦方式 3 按钮 + 快捷操作 + 快捷键说明；宿主 Controls）
    python run_ui.py --realscreen --ui-theme daylight # v26.0/v33.0：宿主窗口配色主题 origin/daylight/nordic/midnight/forest（F9 循环；不改示意屏像素/固件）
    python run_ui.py --realscreen --prefs-file ui_prefs.json # v28.0：读取并保存宿主窗口偏好（UI 配色/body 主题/面板开关+Pin+缩放；只存宿主 UI 状态）
    python run_ui.py --realscreen --body-face back      # v29.0：机身窗单面显示（all/front/back/top；F11 循环；F7 开机身窗）
    python run_ui.py --realscreen --no-auto-arrange    # v30.0/v32.0：关自动整理（显式 flag 优先 prefs；主窗移动/开面板不自动重排；手动整理窗口仍可）
    python run_ui.py --ui-info                         # v35 C1：只读打印宿主屏幕/工作区/DPI/适配分类/预测主窗 JSON 后退出（不建窗/不碰固件；可配 --sim-workarea WxH 显式模拟）
    python run_ui.py --realscreen --ui-scale 1.25      # v35 C2：宿主 UI 缩放模拟（0.75–2.0 或 auto；只改 Tk 字体/布局并在需要时启用紧凑滚动，不改示意屏像素）
    python run_ui.py --realscreen --sim-workarea 1366x728 --ui-scale 1.5  # v35 C2：模拟小屏/缩放工作区（显式模拟；状态栏标注模拟；不改真实显示器）

窗口内容：
  * 屏幕画布：优先显示**固件自己上传的一帧**；拿不到就退到状态面板（并写明「固件尚未绘制」）；
  * 按键区：AF / S1 / S2 / DISP(KEY8F) / MENU(KEY90) / KEY91（直读键；只走各自已接通的折叠快路径：
    S1→mode 3、KEY91→mode 2，其余不假折叠）；--fwmenu/--camera 另有矩阵导航键
    4WU/4WD/4WL/4WR/4WOK（第二行；走固件采样 0x0209BFE8）。
  * --realscreen v34 起 13 键 2 行（7+6）：6 直读 + LIVE + PLAY + 4WU/4WD/4WL/4WR/4WOK；
    v35 P2：MENU 在 Status/Control Panel/selection/Live View 页进/出宿主演示菜单（A1 起），Playback 内也进
    （B1 起）并退出回原回放页；手册印刷 p.20–26（PDF p.22–28）5 类 14 页签只读目录（A1–A4/B1/C1/D1–D4/E1–E4），
    根页 4WL/4WR 切页签、4WU/4WD 选条目、4WOK 进可调 Image Capture Settings 子菜单（3 HostParams + PEF 示例）
    或只读组子项/提示；MENU 返回/退出；宿主演示，非真机菜单树/非实时设置/非固件像素；
  * 状态栏：指令数 / tick / 停机原因 / 帧数 / 按键脏标记。

注意：按键折叠会让调度器停摆（已记录），所以抓帧前会自动用检查点恢复一次（约 1.4 s）。
"""

import argparse
import json
import os
import pathlib
import sys

# v35 C4：pythonw.exe / 无控制台 --windowed 启动时 sys.stdout/stderr 可为 None；
# 直接 reconfigure 会 AttributeError 崩溃。仅在有流时设置 UTF-8（print 在 None 时安全 no-op）。
if sys.stdout is not None:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")   # 管道/重定向时也输出 UTF-8
    except Exception:
        pass
if sys.stderr is not None:
    try:
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

ROOT = pathlib.Path(__file__).resolve().parent
IMAGE = ROOT / "_analysis" / "p0_image.bin"
CHECKPOINT = ROOT / "_checkpoints" / "boot.k3s"
PNG = ROOT / "_analysis" / "frame_ui.png"


def _selfcheck(session):
    """不开窗口的自检：四种屏幕源各抓一次，打印耗时/标注/产物，返回是否全部成功。"""
    import time

    from k3ii.ui.fwmenu import LABEL_MENU, default_stack
    from k3ii.ui.realscreen import RealStatusSource
    from k3ii.ui.screen import (LABEL_FW_TEXT, FirmwareFrameSource,
                                FirmwareMenuSource, FirmwareTextSource,
                                make_default_source)

    print("自检：会话已 boot（%s）" % session.boot_kind)
    cases = [
        ("默认（固件 bring-up 出帧）",
         make_default_source(session, PNG.with_name("frame_selfcheck_default.png"),
                             have_checkpoint=session.boot_kind == "checkpoint")),
        ("固件字库状态页", FirmwareTextSource(session, PNG.with_name("frame_selfcheck_text.png"))),
        ("固件字库菜单页", FirmwareMenuSource(session, PNG.with_name("frame_selfcheck_menu.png"),
                                        model=default_stack())),
        ("真机状态屏（手册字段/近似版式复刻）", RealStatusSource(PNG.with_name("frame_selfcheck_realscreen.png"))),
    ]
    ok = True
    for name, source in cases:
        t0 = time.time()
        try:
            cap = source.capture()
            dt = time.time() - t0
        except Exception as exc:
            print("  [FAIL] %-22s %r" % (name, exc))
            ok = False
            continue
        kind = cap.get("kind")
        note = cap.get("note") or (cap.get("lines") or [""])[0][:40]
        size = cap.get("size") or ""
        path = cap.get("path") or ""
        exists = bool(path) and os.path.exists(path)
        good = (kind == "image" and exists) or kind == "text"
        # 诚实边界：每个屏幕源都必须在窗口里常驻一行标注（caption），空着就算不过
        caption = (getattr(source, "caption", "") or "").strip()
        if not caption:
            print("  [FAIL] %-22s 缺少界面标注（caption 为空）" % name)
            good = False
        ok = ok and good
        print("  [%s] %-22s %5.2fs kind=%-5s size=%-12s %s"
              % ("OK" if good else "FAIL", name, dt, kind, size, note))
        if caption:
            print("         界面标注：%s" % caption)
        info = cap.get("info") or {}
        if "glyph_hits" in info:
            print("         字形缓存：hit=%d miss=%d draw=%d（命中=纯拷贝，像素仍由固件画）"
                  % (info.get("glyph_hits", 0), info.get("glyph_misses", 0),
                     info.get("glyph_draws", 0)))
        ast = getattr(source, "atlas_status", None)
        if ast and ast.get("reason") != "not-used":
            print("         字形图集：ok=%s reason=%s entries=%d primed=%d 读盘 %.2f ms"
                  % (ast.get("ok"), ast.get("reason"), ast.get("entries", 0),
                     ast.get("primed", 0), ast.get("load_ms", 0.0)))
    print("自检标注：背屏=%r；肩屏=%r" % (LABEL_FW_TEXT, "肩屏：宿主绘制（非固件像素）"))
    print("自检结果：%s" % ("全部通过" if ok else "有失败项"))
    return ok


def main(argv=None):
    ap = argparse.ArgumentParser(prog="run_ui")
    ap.add_argument("--cold", action="store_true", help="强制冷启动（不看检查点）")
    ap.add_argument("--no-capture", action="store_true", help="启动时不自动抓帧")
    ap.add_argument("--screen-scale", type=int, default=2, help="抓帧渲染倍率（默认 2）")
    ap.add_argument("--realscreen", action="store_true",
                    help="手册示意屏（路线 A）：按 K-3 II 官方手册 印刷 p.10/12/13/11/14/15（PDF p.12/14/15/13/16/17）近似复刻："
                         "Status Screen → Control Panel（A→Live View→C 三变体；A/LV 24/28、C 20/28；panel 页 4WL/4WR 宿主演示循环）→ Shooting Info Display selection"
                         "（取景器 4 选项 · 仅显示）；DISP/KEY8F 三态循环；LIVE 宿主演示键进 Live View（占位 + 26 字段 HUD）；"
                         "v34 键条 13 键 2 行（7+6）：6 直读 + LIVE + PLAY + 4WU/4WD/4WL/4WR/4WOK；v35 P2 MENU(KEY90) 在 status/panel/select/liveview（A1 起）"
                         "与 Playback 内（B1 起，退出回原回放页）进/出宿主演示菜单：手册 印刷 p.20–26（PDF p.22–28）5 类 14 页签只读目录"
                         "（A1–A4/B1/C1/D1–D4/E1–E4）+ 版面印刷 p.19/PDF p.21；根页 4WL/4WR 切页签、4WU/4WD 选条目、4WOK 进 Image Capture Settings 可调子菜单或只读组子项/提示；"
                         "子菜单 4WL/4WR 改 HostParams、4WOK 确认、MENU 取消；宿主演示，非真机菜单树/非实时相机设置/非固件像素）；"
                         "m60 Playback 组：PLAY（宿主演示键，非真机 Playback 键）+ 4WL/4WR/4WOK →"
                         "（Standard / 5 项 selection 浮层 / Histogram Brightness·RGB；Detailed Still 46 项 / Movies 28 项）；回放画面皆占位，非固件像素；"
                         "v23：常驻『按键说明』（逐键+当前页上下文）；独立『虚拟前/后拨轮』（目标各自循环 16 项，滚轮/横向拖动旋转，轮心=重置所控参数）+ 5 组『参数调节（宿主演示）』台（16 项，−/+ 或滚轮）；只重画 Status/Live View 示意值，不写固件/机内状态")
    ap.add_argument("--float-monitor", action="store_true",
                    help="v24.0：启动后另开独立『浮动屏幕（宿主镜像）』窗口（镜像主窗当前宿主示意屏；1×/2×整数放大、Pin 置顶、抓一帧；非固件像素/非真取景）")
    ap.add_argument("--body-window", action="store_true",
                    help="v24.0：启动后另开独立『机身窗』（三面矢量机体正/背/顶 + 屏/肩屏宿主镜像 + dark/studio 主题；点击仅映射 back.menu→MENU / back.af→AF / front.release→S1；非固件/非贴图）")
    ap.add_argument("--controls-window", action="store_true",
                    help="v25.0：启动后另开独立『控制窗』（宿主 Controls：曝光模式拨盘 P/Sv/Tv/Av/TAv/M/B/X + 对焦方式 AF.S/AF.C/MF + 快捷操作 + 快捷键提示；只改宿主示意值/不做真实 AF/AE）")
    ap.add_argument("--no-auto-arrange", action="store_true",
                    help="v30.0/v32.0：关闭宿主窗口自动整理（默认开：开面板/主窗移动缩放时按屏幕自动重排；关后仅手动『整理窗口』/F10 才重排）。也可在控制窗点『自动整理：开/关』或写 prefs auto_arrange；**显式给这个开关时优先于 --prefs-file 的 auto_arrange**，没给时用 prefs（缺省 true）。")
    ap.add_argument("--prefs-file", metavar="PATH", default=None,
                    help="v28.0：宿主窗口偏好 JSON 路径。提供时启动读取（ui_theme/body_theme/body_face/auto_arrange/三面板 open/float Pin/1×2×），并在变化或关闭时原子写回；只存宿主 UI 状态（不存固件/镜像/检查点/宿主参数）。文件里的 ui_theme/body_theme 优先于 --ui-theme/--theme；损坏/未知值安全回退默认并给状态栏警告。默认不落盘。")
    ap.add_argument("--body-face", choices=("all", "front", "back", "top"), default="all",
                    help="v29.0：机身窗显示面（all 全部三面 / front 正面 / back 背面 / top 顶面）；单面为宿主三面矢量的单面查看，不是六面/贴图。运行中可在机身窗点『面：…』或按 F11 循环；--prefs-file 里的 body_face 优先。")
    ap.add_argument("--ui-theme", choices=("origin", "daylight", "nordic", "midnight", "forest"), default="origin",
                    help="v26.0/v33.0：宿主窗口界面配色主题（origin 暗金默认 / daylight 暖纸浅色 / nordic 冷雾浅色 / midnight 深蓝青 / forest 森绿暗色）；只换宿主 Tk 窗口配色，不改示意屏/镜像像素、不写固件；也可在主窗/面板按 F9 循环或在控制窗点『界面配色』")
    ap.add_argument("--fwtext", action="store_true",
                    help="屏幕区改用固件自己的字库渲染器画状态（B2 档：固件字库渲染 · 宿主触发（非自然调度））")
    ap.add_argument("--fwmenu", action="store_true",
                    help="屏幕区显示一页菜单（固件字库渲染；宿主演示：4WU/4WD 上下移、4WOK 进入、MENU 返回）")
    ap.add_argument("--body", action="store_true",
                    help="窗口上方显示机身外壳（正/背/顶三面矢量示意，可换主题）")
    ap.add_argument("--theme", default="dark", choices=("dark", "studio"),
                    help="机身主题（配合 --body，默认 dark）")
    ap.add_argument("--auto", action="store_true",
                    help="自动刷新（只对廉价源生效：--fwtext/--fwmenu；默认关）")
    ap.add_argument("--camera", action="store_true",
                    help="一条命令看「虚拟相机」= --body --fwmenu（机身 + 背屏固件字库菜单 + 肩屏状态；"
                         "按键条另含四向键 4WU/4WD/4WL/4WR + 4WOK）")
    ap.add_argument("--screenshot", metavar="PNG", default=None,
                    help="不开交互：起窗口、画完第一帧、把**客户区**截成 PNG 后退出")
    ap.add_argument("--ui-info", action="store_true",
                    help="v35.0 C1：只读诊断：打印宿主屏幕/工作区/DPI/适配分类/预测主窗尺寸 JSON 后退出（不建窗、不碰固件/检查点）")
    ap.add_argument("--sim-workarea", metavar="WxH", default=None,
                    help="仅与 --ui-info 或 --realscreen 联用的模拟工作区（如 1366x728；诊断输出 simulated:true；realscreen 用它模拟小屏紧凑窗口/面板排布并在状态栏标注；不改变真实显示器）")
    ap.add_argument("--ui-scale", metavar="auto|0.75..2.0", default="auto",
                    help="v35 C2：宿主 UI 缩放（auto 或 0.75–2.0；与 --realscreen/--ui-info 联用）。改变 Tk 字体缩放并在放大/小屏时启用可滚动紧凑布局；不放大/不修改 PIL 示意屏像素；不碰固件/镜像/检查点")
    ap.add_argument("--selfcheck", action="store_true",
                    help="不打开窗口：依次抓四种屏幕源并打印耗时与标注，全部成功才退出 0")
    args = ap.parse_args(argv)
    from k3ii.ui.viewport import parse_sim_workarea, resolve_ui_scale, viewport_info
    # v35 C2：参数在启动引擎/读镜像前校验；非法值直接退出 2，不落入正常 UI 启动。
    if args.ui_scale is not None and str(args.ui_scale).strip() == "":
        print("参数错误：ui-scale 不能为空（auto 或 0.75..2.00）")
        return 2
    try:
        resolve_ui_scale(args.ui_scale, 1.0)
    except ValueError as exc:
        print("参数错误：%s" % exc)
        return 2
    if args.ui_info:
        sim = None
        if args.sim_workarea is not None:
            try:
                sim = parse_sim_workarea(args.sim_workarea)
            except ValueError as exc:
                print("参数错误：%s" % exc)
                return 2
        print(json.dumps(viewport_info(ui_scale=args.ui_scale, simulated_workarea=sim), ensure_ascii=False, indent=2))
        return 0
    if args.sim_workarea is not None and not args.realscreen:
        print("--sim-workarea 仅用于 --ui-info 或 --realscreen 的模拟工作区（不改变真实窗口/显示器）")
        return 2
    if str(args.ui_scale).strip().lower() not in ("", "auto") and not args.realscreen:
        print("--ui-scale 仅用于 --ui-info 或 --realscreen（宿主窗口缩放；不碰固件）")
        return 2
    sim_workarea = None
    if args.sim_workarea is not None:
        try:
            sim_workarea = parse_sim_workarea(args.sim_workarea)
        except ValueError as exc:
            print("参数错误：%s" % exc)
            return 2
    if args.camera:
        # 只是等价写法，不改变任何语义：便于把它当作单一入口记住
        args.body = True
        args.fwmenu = True

    if not IMAGE.exists():
        print("缺少镜像 %s" % IMAGE)
        print("提示：镜像不进 git，需自行放回该路径。")
        return 2

    from k3ii.ui.app import TkApp
    from k3ii.ui.input import InputBridge
    from k3ii.ui.screen import make_default_source
    from k3ii.ui.session import EmulatorSession, SessionError

    have_ckpt = CHECKPOINT.exists() and not args.cold
    session = EmulatorSession().start()
    try:
        session.boot("checkpoint" if have_ckpt else "cold")
    except SessionError as exc:
        print("启动失败：%s" % exc)
        _close_session(session)
        return 3

    if args.selfcheck:
        ok = _selfcheck(session)
        _close_session(session)
        return 0 if ok else 4

    bridge = InputBridge(session)
    if args.realscreen:
        from k3ii.ui.realscreen import RealStatusSource

        screen = RealStatusSource(PNG.with_name("frame_realscreen.png"))
    elif args.fwmenu:
        from k3ii.ui.fwmenu import default_stack
        from k3ii.ui.screen import FirmwareMenuSource

        # 二级菜单（宿主演示；m46）：4WU/4WD 上下移动，4WOK 确认进入子页，MENU(KEY90) 返回上级。
        # 键名=固件开关名；动作依据手册 PDF p.11；接在宿主演示菜单上仍是界面演示/推断（见 fwmenu 文档）。
        screen = FirmwareMenuSource(session, PNG, model=default_stack())
    elif args.fwtext:
        from k3ii.ui.screen import FirmwareTextSource

        screen = FirmwareTextSource(session, PNG)
    else:
        screen = make_default_source(session, PNG, have_checkpoint=have_ckpt,
                                     scale=int(args.screen_scale))
    body_box = (640, 210) if args.body else None
    # 真机状态屏是 480x320 的 3:2 画面 → 屏幕画布也用 480x320（1:1 像素，不抽样）
    screen_box = (480, 320) if args.realscreen else (640, 200)
    app_kwargs = {}
    if args.realscreen:
        from k3ii.ui.keylabels import REALSCREEN_KEY_ORDER

        # m50/v34：6 直读 + LIVE + PLAY + 4WU/4WD/4WL/4WR/4WOK = 13 键 2 行（7+6；MENU 进宿主演示菜单）
        # v34.1：显式锁 Tk 客户区 1034x1293（=实测所有页 help/caption 的 max reqheight 1293；CUA 外框 1036x1325）。
        # status/caption/help 文案随页变化时 Tk 不再按 reqwidth 自动 792↔1001/1036 抖动、键位不移动。
        app_kwargs = {"key_order": REALSCREEN_KEY_ORDER, "key_box": (640, 132), "main_size": (1034, 1293),
                      "ui_scale": args.ui_scale, "sim_workarea": sim_workarea}
    elif args.fwmenu:
        from k3ii.ui.keylabels import FWMENU_KEY_ORDER

        # 6 个直读键 + 5 个矩阵导航键（自动排成第二行）；键条加高到两行
        app_kwargs = {"key_order": FWMENU_KEY_ORDER, "key_box": (640, 132)}
    app = TkApp(session, bridge, screen, auto_capture=not args.no_capture,
                screen_box=screen_box, body_box=body_box, body_theme=args.theme,
                auto_refresh_ms=1500 if args.auto else 0, ui_theme=getattr(args, "ui_theme", "origin"),
                ui_prefs_path=getattr(args, "prefs_file", None), body_face=getattr(args, "body_face", "all"),
                auto_arrange=(False if getattr(args, "no_auto_arrange", False) else None),   # v32：显式 flag 优先于 prefs
                **app_kwargs)
    if getattr(args, "float_monitor", False):
        app.open_panel("float")          # v24.0：独立浮动屏幕/EVF 镜像窗（宿主镜像）
    if getattr(args, "body_window", False):
        app.open_panel("body")           # v24.0：独立机身窗（三面矢量 + 屏/肩屏宿主镜像）
    if getattr(args, "controls_window", False):
        app.open_panel("controls")       # v25.0：独立控制窗（模式拨盘/对焦按钮/快捷操作/快捷键）
    mode = "检查点模式"
    if args.body:
        mode += "＋机身外壳（%s 主题）" % args.theme
    if args.realscreen:
        mode = ("手册示意屏（路线 A）：K-3 II 四屏 + Playback 组 · 官方手册 印刷 p.10/12/13/11/14–15（PDF p.12/14/15/13/16–17）近似复刻（宿主绘制）"
                "；DISP/KEY8F 三态循环；MENU 进/出宿主演示菜单 P2（5 类 14 页签只读目录：Rec. Mode A1–A4 / Playback B1 / Movie C1 / Set-up D1–D4 / Custom Setting E1–E4；根页 4WL/4WR 切页签、4WU/4WD 选条目、4WOK 进 Image Capture Settings 子菜单或只读组子项；Playback 内 MENU→B1 并退出回原回放页；非真机菜单树/非实时设置）；"
                "LIVE 进 Live View（占位）；PLAY（宿主演示键）+4WL/4WR/4WOK → Playback：selection/Histogram/Detailed Still 46·Movies 28（回放画面占位）"
                "；v23 窗口常驻按键说明 + 独立虚拟前/后拨轮（各自目标可循环 16 项；滚轮/横向拖动旋转；轮心=重置所控参数） + 5 组 16 项参数台（宿主演示；只重画示意值，不写固件/机内状态）")
    elif args.fwmenu:
        mode = ("B2 固件字库菜单（宿主演示：4WU/4WD 上/下移 · 4WOK 进入子页 · MENU(KEY90) 返回上级；"
                "像素/文案固件，排版/层级/触发宿主）")
    elif args.fwtext:
        mode = "B2 固件字库渲染（宿主触发）"
    elif not have_ckpt:
        mode = "冷启动模式：只能看状态面板"
    if args.screenshot:
        # 不开交互：起窗口 -> 让界面把第一帧画完 -> 截**客户区** -> 关掉
        ok = _screenshot(app, args.screenshot)
        app.close()
        _close_session(session)
        return 0 if ok else 5

    print("已打开虚拟界面（%s）；关闭窗口即退出。" % mode)
    try:
        app.run()
    finally:
        app.close()
        _close_session(session)
    return 0


def _close_session(session):
    """关会话；若工作线程仍卡在 emu_start 里，直接 os._exit 跳过 finalize。

    为什么（E49，2026-12-14 用 minidump 定位）：解释器退出时 CPython 会释放 Uc（uc_close），
    而 k3ii-session 守护线程可能还在 unicorn 的 emu_start 里 → unicorn.dll 读已释放内存 → 0xC0000005。
    session.close() 现在会让长 run 在分片边界返回；这里再兜一层：线程真没停下来就硬退出。
    """
    session.close()
    from k3ii.ui.session import hard_exit_if_thread_alive
    hard_exit_if_thread_alive(session)   # E57：与 app.close 共用同一个兜底（E49）


def _screenshot(app, path, seconds=6.0):
    """把当前窗口的**客户区**存成 PNG（不伪造：截的就是这个窗口现在显示的东西）。

    为什么要单独一个函数：Window 上 `GetWindowRect` 会把边框/阴影算进去，
    截出来会混进桌面像素（2026-12-13 踩过），所以这里用 `winfo_id` 拿客户区 HWND，
    再 `GetClientRect` + `ClientToScreen` 换算成屏幕坐标。
    """
    import ctypes
    import ctypes.wintypes as wt
    import time

    deadline = time.time() + float(seconds)
    while time.time() < deadline:          # 抽 Tk 事件循环，让第一帧真的画出来
        app.root.update()
        time.sleep(0.05)
    try:
        from PIL import ImageGrab
    except Exception as exc:               # 没有 Pillow 就如实失败
        print("截图失败：没有 Pillow（%s）" % exc)
        return False
    try:
        hwnd = int(app.root.winfo_id())
        u = ctypes.windll.user32
        rc = wt.RECT()
        u.GetClientRect(hwnd, ctypes.byref(rc))
        origin = wt.POINT(0, 0)
        u.ClientToScreen(hwnd, ctypes.byref(origin))
        box = (origin.x, origin.y, origin.x + rc.right, origin.y + rc.bottom)
        img = ImageGrab.grab(bbox=box)
        img.save(str(path))
    except Exception as exc:
        print("截图失败：%r" % (exc,))
        return False
    print("已截图 %s（%dx%d 客户区）" % (path, img.size[0], img.size[1]))
    return True


if __name__ == "__main__":
    sys.exit(main())
