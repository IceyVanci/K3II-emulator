#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""soak_pytest.py —— 反复跑 pytest 的稳定性 soak 工具（G2 / R2）。

为什么用 '-o addopts=-p no:cacheprovider'：
    pytest.ini 原来是 'addopts = -p no:cacheprovider -p no:faulthandler -q'；
    '-p no:faulthandler' 会关掉 pytest 的 faulthandler 插件（并把唯一能看原生栈的入口关掉），
    再叠一个命令行 '-q' 会变成 '-qq'：全绿时不打印汇总行（crashhunt 报告 §0.5）。
    soak 用 '-o addopts=-p no:cacheprovider' 覆盖 addopts：
      * 保留 cacheprovider 禁用（不写 .pytest_cache）；
      * 不写 '-p no:faulthandler'，再配合解释器 '-X faulthandler' → 原生崩溃时 faulthandler 能打 Python 栈；
      * 只留一个 '-q' → 全绿时也打印 '468 passed, 1 skipped in ...s' 汇总行。
    注意：stderr 里的 'Windows fatal exception: access violation' 可能是 unicorn mem_map 的
    first-chance AV（可恢复、非致命，见 crashhunt 报告 §6.1），不能只看这一行判崩；
    判定以退出码 + 汇总行为主，见 _classify()。

每次 run 记录：
    Get-Date 等价的本地时刻 → 子进程 [python, -X, faulthandler, -m, pytest, <tests>, -q, -o, addopts=-p no:cacheprovider]
    → 退出码、耗时、测试计数/汇总行、stdout/stderr 尾（25 行；全文永久保留在文件）、
    git HEAD（前/后）、工作树脏状态（前/后）、新增 CrashDumps、崩溃判定。
    每次跑完立刻原子写 soak_result.json，并打印一行表。

用法（仓库根；项目解释器 Python 3.13）：
    & $PY -u _analysis/soak/soak_pytest.py --runs 10
    & $PY -u _analysis/soak/soak_pytest.py --dry-run
    & $PY -u _analysis/soak/soak_pytest.py --self-test
    & $PY -u _analysis/soak/soak_pytest.py --tests tests/test_run_profiles.py --runs 1 --out _analysis/soak/smoke --label smoke
    & $PY -u _analysis/soak/soak_pytest.py --resume --runs 4     # 中断后续跑（保留已有 runs）

产物（--out 目录，默认本脚本所在 _analysis/soak/）：
    soak_result.json        机器可读总账（每 run 结束原子重写；含 summary/state）
    run_XX.log              合并全文（头部元数据 + stdout + stderr）；崩溃现场也在
    run_XX.stdout.log       子进程 stdout 原文（子进程直接写文件 → 即使 soak 被杀也不丢）
    run_XX.stderr.log       子进程 stderr 原文（faulthandler 栈在这里）
    soak_result.bak-*.json  若已有 soak_result.json 且非 --resume，覆盖前自动备份

退出码：0 = 所有 run 都 ok；1 = 有非 ok run；130 = 被 Ctrl-C 中断；2 = 用法/环境错误。
"""

import argparse
import datetime as _dt
import json
import os
import pathlib
import platform
import re
import shutil
import statistics
import subprocess
import sys
import time

# 管道/重定向时也输出 UTF-8（否则 Windows 控制台代码页会让中文日志变乱码）
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

# ---- 路径 ---------------------------------------------------------------
REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]   # <repo>/_analysis/soak/soak_pytest.py
DEFAULT_OUT = pathlib.Path(__file__).resolve().parent

SCHEMA = "soak-v1"
TAIL_LINES = 25
# 续跑会改写自身入库账本；它属于 _analysis/soak 的产物，不算「源码脏」。
SOAK_SELF_TRACKED = ("_analysis/soak/soak_result.json",)

PYTEST_ARGS_TEMPLATE = [
    "-X", "faulthandler",
    "-m", "pytest",
    "{tests}",
    "-q",
    "-o", "addopts=-p no:cacheprovider",
]

# Windows NTSTATUS 退出码（>= 0x80000000）→ 名称；其它高位置位按 native_crash 处理。
NTSTATUS = {
    0xC0000005: "EXCEPTION_ACCESS_VIOLATION",
    0xC0000006: "STATUS_IN_PAGE_ERROR",
    0xC000001D: "STATUS_ILLEGAL_INSTRUCTION",
    0xC0000094: "STATUS_INTEGER_DIVIDE_BY_ZERO",
    0xC00000FD: "STATUS_STACK_OVERFLOW",
    0xC0000135: "STATUS_DLL_NOT_FOUND",
    0xC000013A: "STATUS_CONTROL_C_EXIT",
    0xC0000374: "STATUS_HEAP_CORRUPTION",
    0xC0000409: "STATUS_STACK_BUFFER_OVERRUN",
    0xC0000420: "STATUS_ASSERTION_FAILURE",
    0xC0000602: "STATUS_FAIL_FAST_EXCEPTION",
    0x80000003: "STATUS_BREAKPOINT",
}

_CRASH_MARKER_RE = re.compile(
    r"Fatal Python error|Windows fatal exception|Current thread 0x|Thread 0x[0-9a-fA-F]+"
    r"|Segmentation fault|STATUS_ACCESS_VIOLATION|EXCEPTION_ACCESS_VIOLATION"
)

_SUMMARY_COUNT_RE = re.compile(
    r"(\d+)\s+(passed|failed|skipped|errors?|xfailed|xpassed|warnings?|deselected)\b"
)
_SUMMARY_IN_RE = re.compile(r"\bin\s+\d+(?:\.\d+)?s\b")
_PROGRESS_RE = re.compile(r"\[\s*(\d+)%\]")


# ---- 时间/格式小工具 ------------------------------------------------------
def now_local():
    """本机本地时刻（与 PowerShell Get-Date -Format o 同源时钟，带 +08:00 偏移）。"""
    return _dt.datetime.now().astimezone().isoformat(timespec="seconds")


def fmt_duration(sec):
    sec = float(sec)
    if sec < 60:
        return "%.1fs" % sec
    return "%dm%04.1fs" % (int(sec // 60), sec - 60 * int(sec // 60))


def _decode_bytes(raw, prefer="utf-8"):
    """把子进程原始字节解码成文本：UTF-8 → UTF-16（BOM/大量 NUL）→ 系统编码兜底。"""
    if not raw:
        return ""
    if raw.startswith(b"\xff\xfe") or raw.startswith(b"\xfe\xff"):
        try:
            return raw.decode("utf-16", errors="replace")
        except Exception:
            pass
    if raw.count(b"\x00") > max(4, len(raw) // 4):
        try:
            return raw.decode("utf-16-le", errors="replace")
        except Exception:
            pass
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        try:
            return raw.decode(prefer)
        except Exception:
            return raw.decode("utf-8", errors="replace")


def normalize_text(text):
    """统一换行（CRLF / 裸 CR → LF），去掉 NUL。"""
    return text.replace("\x00", "").replace("\r\n", "\n").replace("\r", "\n")


def nonempty_lines(text):
    return [ln.rstrip() for ln in text.split("\n") if ln.strip()]


def tail_lines(text, n=TAIL_LINES):
    lines = nonempty_lines(text)
    return lines[-n:]


# ---- 退出码/输出解析 ------------------------------------------------------
def normalize_exit(rc):
    """返回 (rc_raw, rc_unsigned, ntstatus_hex_or_None, ntstatus_name_or_None)。

    Windows 上 subprocess 的 returncode 可能是 -1073741819 或 3221225477（同一 0xC0000005）；
    POSIX 上负值表示信号，不当作 NTSTATUS。
    """
    raw = int(rc)
    if os.name == "nt":
        u = raw & 0xFFFFFFFF
        if u >= 0x80000000:
            return raw, u, "0x%08X" % u, NTSTATUS.get(u, "UNKNOWN_NTSTATUS")
        return raw, u, None, None
    if raw < 0:
        return raw, raw & 0xFFFFFFFF, None, None
    return raw, raw, None, None


def parse_pytest_summary(lines):
    """从 stdout 行里找 pytest 汇总行，返回 dict 或 None。

    -q（单个）全绿时形如：'468 passed, 1 skipped in 389.12s (0:06:29)'
    失败时形如：'1 failed, 467 passed in 10.00s'；也可能带 warnings / errors。
    """
    for line in reversed(lines):
        s = line.strip()
        if not s:
            continue
        # 允许 pytest 加 === 边框（-q 一般没有）；要求出现 'in <秒>s' 与至少一个计数词
        body = s.strip("= ").strip()
        if not _SUMMARY_IN_RE.search(body):
            continue
        if "no tests ran" in body:
            return {"line": s, "counts": {}, "total": 0, "no_tests_ran": True,
                    "duration_s": _summary_duration(body)}
        pairs = _SUMMARY_COUNT_RE.findall(body)
        if not pairs:
            continue
        counts = {}
        for num, word in pairs:
            key = "error" if word.startswith("error") else (
                "warning" if word.startswith("warning") else word)
            counts[key] = counts.get(key, 0) + int(num)
        total = sum(counts.get(k, 0) for k in
                    ("passed", "failed", "skipped", "error", "xfailed", "xpassed"))
        return {"line": s, "counts": counts, "total": total, "no_tests_ran": False,
                "duration_s": _summary_duration(body)}
    return None


def _summary_duration(body):
    m = re.search(r"\bin\s+(\d+(?:\.\d+)?)s\b", body)
    return float(m.group(1)) if m else None


def parse_failed_tests(lines, limit=50):
    out = []
    for ln in lines:
        s = ln.strip()
        if re.match(r"^(FAILED|ERROR)\s+\S", s) or s.startswith("ERROR collecting "):
            if s not in out:
                out.append(s)
            if len(out) >= limit:
                break
    return out


def last_progress(lines):
    for ln in reversed(lines):
        m = _PROGRESS_RE.search(ln)
        if m:
            return int(m.group(1))
    return None


def classify_run(exit_code, timed_out=False, interrupted=False,
                 stdout_text="", stderr_text="", summary=None):
    """判定一次 run 的形态：ok / test_failure / pytest_error / interrupted /
    native_crash / timeout / abnormal_exit / ok_no_summary。

    判据（按优先级）：
      1. interrupted / timed_out → 直接记；
      2. 退出码是 NTSTATUS（高位 0x80000000 置位）→ native_crash（不用管有没有汇总行）；
      3. 有 pytest 汇总行：exit 0 且无 failed/error → ok；有 failed/error → test_failure；
         exit 2 且无 failed/error → interrupted；其它非零 → pytest_error；
      4. 没有汇总行：exit 0 → ok_no_summary；否则 abnormal_exit；
         若 stderr 出现 'Fatal Python error' 等致命标记同时退出码不是 NTSTATUS，
         仍按 abnormal_exit 记，但在 notes 里注明致命标记（POSIX 信号另由负退出码覆盖）。
    """
    raw, unsigned, nthex, ntname = normalize_exit(exit_code)
    stdout_text = normalize_text(stdout_text or "")
    stderr_text = normalize_text(stderr_text or "")
    out_lines = stdout_text.split("\n")
    err_lines = stderr_text.split("\n")
    av_noise = sum(1 for ln in err_lines if "Windows fatal exception" in ln)
    crash_markers = [ln.strip() for ln in err_lines if _CRASH_MARKER_RE.search(ln)]
    summary = summary if summary is not None else parse_pytest_summary(out_lines)
    counts = (summary or {}).get("counts") or {}
    failed = parse_failed_tests(out_lines + err_lines)
    progress = last_progress(out_lines)

    base = {
        "exit_code": raw,
        "exit_code_unsigned": unsigned,
        "exit_hex": ("0x%08X" % unsigned) if os.name == "nt" else None,
        "ntstatus": nthex,
        "ntstatus_name": ntname,
        "summary": summary,
        "test_counts": counts,
        "tests_total": (summary or {}).get("total"),
        "failed_tests": failed,
        "progress_last_percent": progress,
        "av_noise_lines": av_noise,
        "crash_marker_lines": crash_markers[:40],
    }

    if interrupted:
        base.update(status="interrupted", is_crash=False, is_ok=False,
                    notes="被 Ctrl-C 中断（已杀子进程树）")
        return base
    if timed_out:
        base.update(status="timeout", is_crash=False, is_ok=False,
                    notes="超过 --timeout（已 taskkill /T 杀子进程树）——可能是挂起/死锁")
        return base
    if nthex is not None:
        base.update(status="native_crash", is_crash=True, is_ok=False,
                    notes="NTSTATUS %s（%s）；退出码 0x%08X；见 stderr 的 faulthandler 栈与 run_XX.log"
                          % (nthex, ntname, unsigned))
        return base

    if summary is not None:
        n_failed = counts.get("failed", 0) + counts.get("error", 0)
        if raw == 0 and n_failed == 0 and not summary.get("no_tests_ran"):
            base.update(status="ok", is_crash=False, is_ok=True, notes="")
            return base
        if raw == 0 and summary.get("no_tests_ran"):
            base.update(status="ok_no_summary", is_crash=False, is_ok=False,
                        notes="exit 0 但输出 'no tests ran'（目标是否选错？）")
            return base
        if n_failed > 0:
            base.update(status="test_failure", is_crash=False, is_ok=False,
                        notes="用例失败/错误 %d 项（非原生崩溃；看 failed_tests 与 run_XX.log）" % n_failed)
            return base
        if raw == 2:
            base.update(status="interrupted", is_crash=False, is_ok=False,
                        notes="pytest exit 2（被中断，如 KeyboardInterrupt）")
            return base
        base.update(status="pytest_error", is_crash=False, is_ok=False,
                    notes="pytest 非零退出（exit %d）且汇总行无 failed/error（用法/内部错误/未收集）" % raw)
        return base

    # 没有汇总行
    if raw == 0:
        base.update(status="ok_no_summary", is_crash=False, is_ok=False,
                    notes="exit 0 但没找到 pytest 汇总行（-q 是否被叠加成 -qq？）")
        return base
    base.update(status="abnormal_exit", is_crash=False, is_ok=False,
                notes="非零退出（%d）且没有 pytest 汇总行；%s"
                      % (raw, "有致命标记" if crash_markers else "无致命标记"))
    return base


# ---- 环境/现场采集 --------------------------------------------------------
def _run_cmd(args, timeout=20):
    try:
        p = subprocess.run(args, cwd=str(REPO_ROOT), capture_output=True, timeout=timeout)
        out = _decode_bytes(p.stdout)
        err = _decode_bytes(p.stderr)
        return p.returncode, out, err
    except Exception as exc:  # noqa: BLE001 - 采集失败要如实记录，不掩
        return None, "", "%r" % (exc,)


def git_snapshot():
    """记录 HEAD 与工作树状态；把 soak 自身产物与其他未跟踪文件分开。"""
    rc_h, head, err_h = _run_cmd(["git", "rev-parse", "--short", "HEAD"])
    rc_s, status, err_s = _run_cmd(["git", "status", "--porcelain"])
    lines = [ln for ln in normalize_text(status).split("\n") if ln.strip()] if rc_s == 0 else []
    tracked, tracked_soak, untracked_soak, untracked_other, untracked_analysis = [], [], [], [], []
    for ln in lines:
        path = ln[3:].strip() if len(ln) > 3 else ln.strip()
        if ln.startswith("??"):
            if path.startswith("_analysis/soak/") or "/_analysis/soak/" in path:
                untracked_soak.append(path)
            elif path.startswith("_analysis/"):
                untracked_analysis.append(path)      # R1/R3 等的分析产物（pytest 不 import）
            else:
                untracked_other.append(path)         # k3ii/tests/根目录新文件 → 可能影响测试
        elif path.replace("\\", "/") in SOAK_SELF_TRACKED:
            tracked_soak.append(ln.strip())         # 自己的账本被续跑改写：记录但不计 source_dirty
        else:
            tracked.append(ln.strip())
    snap = {
        "head": head.strip() if rc_h == 0 else None,
        "git_error": (err_h.strip() or err_s.strip()) or None,
        "dirty": bool(lines),
        "status_porcelain": lines[:80],
        "dirty_tracked": tracked[:80],
        "dirty_tracked_soak": tracked_soak[:80],
        "dirty_untracked_soak": bool(untracked_soak),
        "dirty_untracked_analysis": untracked_analysis[:80],
        "dirty_untracked_other": untracked_other[:80],
        # source_dirty = 被跟踪源码有改动，或 _analysis/ 之外出现新文件（可能影响 pytest）；
        # 不含 soak 自己的账本（SOAK_SELF_TRACKED）。
        "source_dirty": bool(tracked) or bool(untracked_other),
    }
    return snap


def crashdumps_snapshot():
    """%LOCALAPPDATA%/CrashDumps 现有 dump 快照（本机 WER 唯一真正落盘处，见 crashhunt §2.1）。"""
    base = os.environ.get("LOCALAPPDATA")
    info = {"dir": None, "exists": False, "error": None, "dumps": {}}
    if not base:
        return info
    d = pathlib.Path(base) / "CrashDumps"
    info["dir"] = str(d)
    try:
        if d.is_dir():
            info["exists"] = True
            for p in d.glob("*.dmp"):
                try:
                    st = p.stat()
                    info["dumps"][p.name] = {"size": st.st_size, "mtime": st.st_mtime}
                except OSError:
                    continue
    except Exception as exc:  # noqa: BLE001
        info["error"] = "%r" % (exc,)
    return info


def _new_dumps(before, after):
    old = before.get("dumps", {}) if before else {}
    now = after.get("dumps", {}) if after else {}
    out = []
    for name, meta in now.items():
        if name not in old or old[name].get("mtime") != meta.get("mtime"):
            out.append({"name": name,
                        "path": str(pathlib.Path(after["dir"]) / name),
                        "size": meta.get("size"), "mtime": meta.get("mtime")})
    out.sort(key=lambda x: x["name"])
    return out


def _kill_tree(proc):
    """杀掉子进程树（pytest 里的测试会再起 run_demo 等子进程）。"""
    killed = []
    try:
        if os.name == "nt":
            r = subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                               capture_output=True, timeout=15)
            killed.append("taskkill rc=%s" % r.returncode)
    except Exception as exc:  # noqa: BLE001
        killed.append("taskkill error: %r" % (exc,))
    try:
        proc.kill()
        killed.append("proc.kill")
    except Exception as exc:  # noqa: BLE001
        killed.append("proc.kill error: %r" % (exc,))
    return killed


def _read_text_file(path):
    try:
        return _decode_bytes(pathlib.Path(path).read_bytes())
    except Exception as exc:  # noqa: BLE001
        return "<读取失败: %r>" % (exc,)


def _atomic_write_json(path, obj):
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp.%d" % os.getpid())
    data = json.dumps(obj, ensure_ascii=False, indent=2)
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write(data)
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def _build_command(tests_target):
    return [sys.executable] + [a.format(tests=tests_target) for a in PYTEST_ARGS_TEMPLATE]


# ---- 单次 run ------------------------------------------------------------
def execute_one(run_no, planned, args, out_dir, python_exe):
    started = now_local()
    t_wall0 = time.time()
    t_mono0 = time.monotonic()

    stdout_path = out_dir / ("run_%02d.stdout.log" % run_no)
    stderr_path = out_dir / ("run_%02d.stderr.log" % run_no)
    log_path = out_dir / ("run_%02d.log" % run_no)
    command = _build_command(args.tests)

    env = os.environ.copy()
    env_notes = {}
    removed_addopts = env.pop("PYTEST_ADDOPTS", None)
    if removed_addopts is not None:
        env_notes["removed_PYTEST_ADDOPTS"] = removed_addopts
    overrides = {
        "PYTHONUNBUFFERED": "1",          # 崩溃前尽量把已产生的输出落到文件
        "PYTHONIOENCODING": "utf-8",      # 子进程 stdout/stderr 统一 UTF-8，父进程可解码
        "PYTHONFAULTHANDLER": "1",        # 与 -X faulthandler 双保险
    }
    env.update(overrides)
    env_notes["set"] = overrides

    git_before = git_snapshot()
    dumps_before = crashdumps_snapshot()

    timed_out = False
    interrupted = False
    kill_notes = []
    returncode = None
    spawn_error = None
    t_wall_end = None
    t_mono_end = None
    proc = None
    out_f = err_f = None
    try:
        out_f = open(stdout_path, "wb")
        err_f = open(stderr_path, "wb")
        proc = subprocess.Popen(command, cwd=str(REPO_ROOT), env=env,
                                stdout=out_f, stderr=err_f, stdin=subprocess.DEVNULL)
        try:
            proc.wait(timeout=(args.timeout if args.timeout and args.timeout > 0 else None))
        except subprocess.TimeoutExpired:
            timed_out = True
            kill_notes = _kill_tree(proc)
            try:
                proc.wait(timeout=20)
            except Exception as exc:  # noqa: BLE001
                kill_notes.append("wait-after-kill: %r" % (exc,))
        except KeyboardInterrupt:
            interrupted = True
            kill_notes = _kill_tree(proc)
            try:
                proc.wait(timeout=15)
            except Exception as exc:  # noqa: BLE001
                kill_notes.append("wait-after-int: %r" % (exc,))
        returncode = proc.returncode
    except Exception as exc:  # noqa: BLE001 - 起子进程失败也要落盘
        spawn_error = "%r" % (exc,)
    finally:
        t_wall_end = time.time()
        t_mono_end = time.monotonic()
        for fh in (out_f, err_f):
            try:
                if fh is not None:
                    fh.flush()
                    fh.close()
            except Exception:
                pass

    stdout_text = normalize_text(_read_text_file(stdout_path))
    stderr_text = normalize_text(_read_text_file(stderr_path))
    finished = now_local()
    duration = t_mono_end - t_mono0

    # 崩溃后 WER 写 dump 可能略有延迟：有需要时最多再等 3 s 看新增 dump
    dumps_after = crashdumps_snapshot()
    new_dumps = _new_dumps(dumps_before, dumps_after)
    looks_bad = (spawn_error is not None or timed_out or interrupted
                 or returncode != 0 or (returncode is None))
    if looks_bad and not new_dumps:
        for _ in range(6):
            time.sleep(0.5)
            dumps_after = crashdumps_snapshot()
            new_dumps = _new_dumps(dumps_before, dumps_after)
            if new_dumps:
                break

    git_after = git_snapshot()

    if spawn_error is not None:
        cls = {"status": "spawn_error", "is_crash": False, "is_ok": False,
               "exit_code": None, "exit_code_unsigned": None, "exit_hex": None,
               "ntstatus": None, "ntstatus_name": None, "summary": None,
               "test_counts": {}, "tests_total": None, "failed_tests": [],
               "progress_last_percent": None, "av_noise_lines": 0,
               "crash_marker_lines": [], "notes": "子进程启动失败：%s" % spawn_error}
    else:
        cls = classify_run(returncode, timed_out=timed_out, interrupted=interrupted,
                           stdout_text=stdout_text, stderr_text=stderr_text)
    if kill_notes:
        cls["kill_notes"] = kill_notes
    if interrupted:
        cls["status"] = "interrupted"

    # 合并全文日志：头部元数据 + stdout + stderr（无论是否崩溃都保留全文）
    header = [
        "# soak_pytest run %02d/%02d" % (run_no, planned),
        "# label: %s" % args.label,
        "# started: %s" % started,
        "# finished: %s" % finished,
        "# duration_s: %.2f" % duration,
        "# command: %s" % json.dumps(command, ensure_ascii=False),
        "# cwd: %s" % REPO_ROOT,
        "# python: %s" % python_exe,
        "# tests_target: %s" % args.tests,
        "# exit_code: %r (unsigned=%r, hex=%s, ntstatus=%s %s)" % (
            cls.get("exit_code"), cls.get("exit_code_unsigned"), cls.get("exit_hex"),
            cls.get("ntstatus"), cls.get("ntstatus_name")),
        "# status: %s" % cls.get("status"),
        "# summary: %s" % ((cls.get("summary") or {}).get("line")),
        "# git_head_start: %s  git_head_end: %s" % (
            git_before.get("head"), git_after.get("head")),
        "# dirty_start: %s  dirty_end: %s" % (
            git_before.get("dirty"), git_after.get("dirty")),
        "",
        "===== STDOUT =====",
    ]
    log_text = "\n".join(header) + "\n" + stdout_text
    if not log_text.endswith("\n"):
        log_text += "\n"
    log_text += "\n===== STDERR =====\n" + stderr_text
    if not log_text.endswith("\n"):
        log_text += "\n"
    try:
        log_path.write_text(log_text, encoding="utf-8", newline="\n")
    except Exception as exc:  # noqa: BLE001
        cls.setdefault("notes", "")
        cls["notes"] = (cls["notes"] + " ; " if cls["notes"] else "") + "合并日志写入失败: %r" % (exc,)

    git_block = {
        "head_start": git_before.get("head"),
        "head_end": git_after.get("head"),
        "head_changed": git_before.get("head") != git_after.get("head"),
        "dirty_start": git_before.get("dirty"),
        "dirty_end": git_after.get("dirty"),
        "source_dirty_start": git_before.get("source_dirty"),
        "source_dirty_end": git_after.get("source_dirty"),
        "dirty_tracked_start": git_before.get("dirty_tracked"),
        "dirty_tracked_end": git_after.get("dirty_tracked"),
        "dirty_tracked_soak_start": git_before.get("dirty_tracked_soak"),
        "dirty_tracked_soak_end": git_after.get("dirty_tracked_soak"),
        "untracked_other_start": git_before.get("dirty_untracked_other"),
        "untracked_other_end": git_after.get("dirty_untracked_other"),
        "untracked_analysis_start": git_before.get("dirty_untracked_analysis"),
        "untracked_analysis_end": git_after.get("dirty_untracked_analysis"),
        "untracked_soak_start": git_before.get("dirty_untracked_soak"),
        "untracked_soak_end": git_after.get("dirty_untracked_soak"),
        "status_porcelain_start": git_before.get("status_porcelain"),
        "status_porcelain_end": git_after.get("status_porcelain"),
    }

    run = {
        "run": run_no,
        "planned": planned,
        "label": args.label,
        "started_at": started,
        "finished_at": finished,
        "duration_s": round(duration, 2),
        "status": cls.get("status"),
        "is_ok": bool(cls.get("is_ok")),
        "is_crash": bool(cls.get("is_crash")),
        "exit_code": cls.get("exit_code"),
        "exit_code_unsigned": cls.get("exit_code_unsigned"),
        "exit_hex": cls.get("exit_hex"),
        "ntstatus": cls.get("ntstatus"),
        "ntstatus_name": cls.get("ntstatus_name"),
        "summary_line": (cls.get("summary") or {}).get("line"),
        "test_counts": cls.get("test_counts"),
        "tests_total": cls.get("tests_total"),
        "failed_tests": cls.get("failed_tests"),
        "progress_last_percent": cls.get("progress_last_percent"),
        "av_noise_lines": cls.get("av_noise_lines"),
        "crash_marker_lines": cls.get("crash_marker_lines"),
        "notes": cls.get("notes", ""),
        "kill_notes": cls.get("kill_notes", []),
        "timeout_s": args.timeout,
        "tests_target": args.tests,
        "command": command,
        "cwd": str(REPO_ROOT),
        "python": python_exe,
        "env_notes": env_notes,
        "git": git_block,
        "stdout_bytes": len(stdout_text.encode("utf-8", "replace")),
        "stderr_bytes": len(stderr_text.encode("utf-8", "replace")),
        "stdout_lines": len(stdout_text.split("\n")),
        "stderr_lines": len(stderr_text.split("\n")),
        "stdout_tail": tail_lines(stdout_text, TAIL_LINES),
        "stderr_tail": tail_lines(stderr_text, TAIL_LINES),
        "log_file": str(log_path),
        "stdout_file": str(stdout_path),
        "stderr_file": str(stderr_path),
        "crashdumps": {
            "dir": dumps_before.get("dir"),
            "before_count": len(dumps_before.get("dumps", {})),
            "new": new_dumps,
        },
    }
    return run


# ---- 汇总/展示 ------------------------------------------------------------
def summarize_runs(runs):
    if not runs:
        return {"runs": 0, "ok": 0, "non_ok": 0, "crashes": 0, "failures": 0,
                "timeouts": 0, "statuses": {}, "exit_codes": {}, "durations_s": {},
                "tests": {"min": None, "max": None, "values": []},
                "heads": [], "source_dirty_runs": []}
    statuses = {}
    exits = {}
    durs = []
    tests_seen = []
    heads = []
    dirty_runs = []
    for r in runs:
        statuses[r["status"]] = statuses.get(r["status"], 0) + 1
        exits[str(r["exit_code"])] = exits.get(str(r["exit_code"]), 0) + 1
        durs.append(float(r["duration_s"]))
        if r.get("tests_total") is not None:
            tests_seen.append(r["tests_total"])
        h = r["git"].get("head_start")
        if h and h not in heads:
            heads.append(h)
        if r["git"].get("source_dirty_start") or r["git"].get("source_dirty_end"):
            dirty_runs.append(r["run"])
    d = {"min": round(min(durs), 2), "max": round(max(durs), 2),
         "mean": round(statistics.mean(durs), 2),
         "median": round(statistics.median(durs), 2),
         "total": round(sum(durs), 2)}
    return {
        "runs": len(runs),
        "ok": statuses.get("ok", 0),
        "non_ok": len(runs) - statuses.get("ok", 0),
        "crashes": sum(1 for r in runs if r.get("is_crash")),
        "failures": sum(1 for r in runs if r.get("status") == "test_failure"),
        "timeouts": statuses.get("timeout", 0),
        "statuses": statuses,
        "exit_codes": exits,
        "durations_s": d,
        "tests": {"min": min(tests_seen) if tests_seen else None,
                  "max": max(tests_seen) if tests_seen else None,
                  "values": tests_seen},
        "heads": heads,
        "source_dirty_runs": dirty_runs,
    }


def format_row(run, planned):
    counts = run.get("test_counts") or {}
    if counts:
        t = "%s: %s" % (run.get("tests_total"), ", ".join(
            "%s %s" % (v, k) for k, v in counts.items() if k != "warning"))
    else:
        t = "? (no summary)"
    g = run.get("git") or {}
    dirty = "dirty-source" if (g.get("source_dirty_start") or g.get("source_dirty_end")) else "clean"
    extra = ""
    if run.get("is_crash"):
        extra = "  NTSTATUS=%s(%s)" % (run.get("ntstatus"), run.get("ntstatus_name"))
        nd = (run.get("crashdumps") or {}).get("new") or []
        if nd:
            extra += "  new_dumps=%d" % len(nd)
    elif run.get("av_noise_lines"):
        extra = "  av_noise=%d" % run["av_noise_lines"]
    return ("[run %02d/%02d] %s → %s  exit=%s(%s)  dur=%s  tests=[%s]  status=%s  head=%s  %s%s  log=%s"
            % (run["run"], planned, run["started_at"][11:19], run["finished_at"][11:19],
               run["exit_code"], run.get("exit_hex") or "-", fmt_duration(run["duration_s"]),
               t, run["status"], g.get("head_start") or "?", dirty, extra,
               pathlib.Path(run["log_file"]).name))


def print_final_table(runs, planned):
    print("")
    print("=" * 100)
    print("soak 汇总（%d/%d 次）" % (len(runs), planned))
    print("%-4s %-8s %-8s %-9s %-15s %-12s %-9s %-14s %s" % (
        "run", "start", "dur", "exit", "status", "tests", "head", "dirty", "log"))
    for r in runs:
        g = r.get("git") or {}
        dirty = "dirty-src" if (g.get("source_dirty_start") or g.get("source_dirty_end")) else "clean"
        tests = r.get("tests_total")
        print("%-4s %-8s %-8s %-9s %-15s %-12s %-9s %-14s %s" % (
            r["run"], r["started_at"][11:19], fmt_duration(r["duration_s"]),
            r.get("exit_hex") or str(r["exit_code"]), r["status"],
            tests if tests is not None else "?", g.get("head_start") or "?",
            dirty, pathlib.Path(r["log_file"]).name))
    s = summarize_runs(runs)
    print("-" * 100)
    print("状态: %s" % json.dumps(s["statuses"], ensure_ascii=False))
    print("退出码: %s" % json.dumps(s["exit_codes"], ensure_ascii=False))
    if s["runs"]:
        d = s["durations_s"]
        print("耗时: min=%s median=%s mean=%s max=%s total=%s"
              % (fmt_duration(d["min"]), fmt_duration(d["median"]),
                 fmt_duration(d["mean"]), fmt_duration(d["max"]), fmt_duration(d["total"])))
        print("测试数: %s" % (s["tests"]["values"]))
        print("HEAD: %s ；source dirty runs: %s" % (s["heads"], s["source_dirty_runs"] or "无"))
    print("=" * 100)


# ---- 自检（不跑 pytest） ---------------------------------------------------
def selftest():
    """用合成样本检查解析/判定逻辑；不启动 pytest、不写文件。"""
    ok_stdout = ".... [ 66%]\n.... [100%]\n\n467 passed, 1 skipped in 389.12s (0:06:29)\n"
    noise_stderr = ("Windows fatal exception: access violation\n\nCurrent thread 0x00001234:\n"
                    "  File \"unicorn.py\", line 831 in mem_map\n") * 9
    r = classify_run(0, stdout_text=ok_stdout, stderr_text=noise_stderr)
    assert r["status"] == "ok", r
    assert r["test_counts"] == {"passed": 467, "skipped": 1}, r
    assert r["tests_total"] == 468, r
    assert r["av_noise_lines"] == 9, r["av_noise_lines"]
    assert r["progress_last_percent"] == 100, r

    fail_stdout = ("..F. [ 50%]\n\n=== short test summary info ===\n"
                   "FAILED tests/test_x.py::test_y - assert 1 == 2\n"
                   "1 failed, 467 passed in 10.00s\n")
    r = classify_run(1, stdout_text=fail_stdout)
    assert r["status"] == "test_failure", r
    assert r["failed_tests"] == ["FAILED tests/test_x.py::test_y - assert 1 == 2"], r["failed_tests"]
    assert r["test_counts"] == {"failed": 1, "passed": 467}, r

    for rc in (-1073741819, 3221225477, 0xC0000005):
        r = classify_run(rc, stdout_text=".... [ 82%]\n",
                         stderr_text="Windows fatal exception: access violation\n"
                                     "Current thread 0x0000abcd (most recent call first):\n")
        assert r["status"] == "native_crash", (rc, r)
        assert r["ntstatus"] == "0xC0000005", r
        assert r["ntstatus_name"] == "EXCEPTION_ACCESS_VIOLATION", r
        assert r["is_crash"] is True

    r = classify_run(3221225477, stdout_text=ok_stdout, stderr_text="")
    assert r["status"] == "native_crash", "NTSTATUS 优先于汇总行"

    r = classify_run(0, timed_out=True)
    assert r["status"] == "timeout" and not r["is_ok"]
    r = classify_run(0, interrupted=True)
    assert r["status"] == "interrupted"
    r = classify_run(2, stdout_text="..\n2 passed in 1.0s\n")
    assert r["status"] == "interrupted", r
    r = classify_run(4, stdout_text="ERROR: usage error\n")
    assert r["status"] == "abnormal_exit", r
    r = classify_run(0, stdout_text="....\n")
    assert r["status"] == "ok_no_summary", r
    r = classify_run(0, stdout_text="no tests ran in 0.01s\n")
    assert r["status"] == "ok_no_summary", r
    r = classify_run(1, stdout_text="468 passed, 1 skipped in 1.0s\n")
    assert r["status"] == "pytest_error", r

    s = parse_pytest_summary(["1 failed, 2 errors, 466 passed, 1 skipped, 3 warnings in 3.2s"])
    assert s["counts"] == {"failed": 1, "error": 2, "passed": 466, "skipped": 1, "warning": 3}, s
    assert s["total"] == 470, s
    assert _decode_bytes(b"\xff\xfe" + "abc".encode("utf-16-le")) == "abc"
    assert normalize_text("a\r\nb\rc\x00") == "a\nb\nc"
    assert _summary_duration("468 passed in 389.12s (0:06:29)") == 389.12
    print("self-test: 全部通过（分类/解析/解码断言）")
    return 0


# ---- 主流程 ---------------------------------------------------------------
def build_parser():
    ap = argparse.ArgumentParser(
        prog="soak_pytest.py",
        description="反复跑 pytest 的 soak 工具：每次落盘结果 + 完整日志 + 退出码/崩溃判定。")
    ap.add_argument("--runs", type=int, default=10,
                    help="本次跑多少次（默认 10；0 = 不跑，只打印计划/已有汇总）")
    ap.add_argument("--out", default=None,
                    help="输出目录；相对路径相对仓库根解析；默认 = 本脚本所在 _analysis/soak/")
    ap.add_argument("--tests", default="tests",
                    help="传给 pytest 的目标（默认 tests；相对仓库根）")
    ap.add_argument("--label", default=None,
                    help="标签，写入 JSON/日志（默认 soak；--resume 时沿用旧标签）")
    ap.add_argument("--timeout", type=float, default=1500.0,
                    help="单次 run 超时秒数（默认 1500；0=不限；超时 taskkill /T 并记 timeout）")
    ap.add_argument("--dry-run", action="store_true",
                    help="只打印计划（命令/cwd/输出目录/git 状态），不启动 pytest")
    ap.add_argument("--self-test", action="store_true",
                    help="跑内置自检（合成样本验证分类/解析逻辑），不启动 pytest")
    ap.add_argument("--resume", action="store_true",
                    help="续跑：保留已有 soak_result.json 的 runs，再追加 --runs 次")
    return ap


def main(argv=None):
    args = build_parser().parse_args(argv)

    if args.self_test:
        return selftest()

    out_dir = pathlib.Path(args.out) if args.out else DEFAULT_OUT
    if not out_dir.is_absolute():
        out_dir = (REPO_ROOT / out_dir)
    out_dir = out_dir.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    result_path = out_dir / "soak_result.json"

    python_exe = sys.executable
    command = _build_command(args.tests)

    git0 = git_snapshot()
    result = {
        "schema": SCHEMA,
        "label": args.label or "soak",
        "state": "planned",
        "created_at": now_local(),
        "updated_at": now_local(),
        "started_at": None,
        "finished_at": None,
        "planned_runs": args.runs,
        "runs_completed": 0,
        "tests_target": args.tests,
        "tests_target_abs": str((REPO_ROOT / args.tests).resolve())
                            if not pathlib.Path(args.tests).is_absolute() else args.tests,
        "out_dir": str(out_dir),
        "repo_root": str(REPO_ROOT),
        "python": python_exe,
        "python_version": sys.version.split()[0],
        "platform": platform.platform(),
        "cpu_count": os.cpu_count(),
        "cwd_at_launch": os.getcwd(),
        "command": command,
        "command_pretty": " ".join(
            ('"%s"' % a if (" " in a) else a) for a in command),
        "env_overrides": {
            "PYTHONUNBUFFERED": "1", "PYTHONIOENCODING": "utf-8",
            "PYTHONFAULTHANDLER": "1",
            "removed_PYTEST_ADDOPTS": (os.environ.get("PYTEST_ADDOPTS")
                                       if "PYTEST_ADDOPTS" in os.environ else None),
        },
        "timeout_s": args.timeout,
        "git_at_start": git0,
        "previous_result_backup": None,
        "resumed": False,
        "runs": [],
        "summary": summarize_runs([]),
        "notes": "",
    }

    # --resume：读旧结果，保留 runs
    prev_runs = []
    if args.resume and result_path.exists():
        try:
            prev = json.loads(result_path.read_text(encoding="utf-8"))
            if prev.get("tests_target") not in (None, args.tests):
                print("错误：--resume 的 --tests=%r 与已有结果 %r 不一致；拒绝混跑。"
                      % (args.tests, prev.get("tests_target")))
                return 2
            prev_runs = list(prev.get("runs") or [])
            if args.label is None and prev.get("label"):
                result["label"] = prev["label"]
            result["resumed"] = True
            result["resume_from"] = prev.get("runs_completed", len(prev_runs))
            result["created_at"] = prev.get("created_at") or result["created_at"]
            result["git_at_start"] = prev.get("git_at_start") or git0
            result["notes"] = "resumed at %s from %d prior runs" % (now_local(), len(prev_runs))
            print("resume：保留已有 %d 次 run，再追加 %d 次（总计划 %d）"
                  % (len(prev_runs), args.runs, len(prev_runs) + args.runs))
        except Exception as exc:  # noqa: BLE001
            print("错误：--resume 读取 %s 失败：%r" % (result_path, exc))
            return 2
    elif args.runs > 0 and not args.dry_run and result_path.exists():
        # 先不备份：等确认不是 --dry-run / --runs 0 之后，在真正开跑前再备份（见下）
        pass

    if args.runs < 0:
        print("错误：--runs 不能为负")
        return 2
    if args.runs == 0:
        old_runs = prev_runs
        if old_runs:
            print_final_table(old_runs, len(old_runs))
        else:
            print("--runs 0：未运行。计划命令：")
            print("  " + result["command_pretty"])
            print("  cwd=%s" % REPO_ROOT)
            print("  out=%s" % out_dir)
            print("  git=head %s dirty=%s" % (git0.get("head"), git0.get("dirty")))
        return 0

    planned = len(prev_runs) + args.runs
    result["planned_runs"] = planned
    result["runs"] = prev_runs
    result["runs_completed"] = len(prev_runs)
    result["summary"] = summarize_runs(prev_runs)

    if args.dry_run:
        print("dry-run：不启动 pytest。")
        print("  repo_root : %s" % REPO_ROOT)
        print("  python    : %s (%s)" % (python_exe, sys.version.split()[0]))
        print("  cwd       : %s" % REPO_ROOT)
        print("  command   : %s" % result["command_pretty"])
        print("  tests     : %s -> %s" % (args.tests, result["tests_target_abs"]))
        print("  out_dir   : %s" % out_dir)
        print("  runs      : %d（已有 %d，本次追加 %d）" % (planned, len(prev_runs), args.runs))
        print("  timeout   : %s s/run" % args.timeout)
        print("  git       : head=%s dirty=%s source_dirty=%s"
              % (git0.get("head"), git0.get("dirty"), git0.get("source_dirty")))
        print("  result    : %s" % result_path)
        return 0

    # 真正要跑：若已有旧结果且非 --resume，先备份再覆盖（--dry-run/--runs 0 不产生副作用）
    if (not args.resume) and result_path.exists():
        backup = out_dir / ("soak_result.bak-%s.json"
                            % _dt.datetime.now().strftime("%Y%m%d-%H%M%S"))
        try:
            shutil.copy2(result_path, backup)
            result["previous_result_backup"] = str(backup)
            print("已有 soak_result.json，已备份到 %s，本次重新开始。" % backup.name)
        except Exception as exc:  # noqa: BLE001
            print("警告：备份旧 soak_result.json 失败：%r（继续，稍后会被覆盖）" % (exc,))

    # 开跑：先落一份 state=running，便于外部观察“已启动”
    if not prev_runs:
        result["started_at"] = now_local()
    result["state"] = "running"
    result["updated_at"] = now_local()
    _atomic_write_json(result_path, result)
    print("=" * 100)
    print("soak 启动：label=%s runs=%d（已有 %d）tests=%s timeout=%ss"
          % (result["label"], planned, len(prev_runs), args.tests, args.timeout))
    print("command: %s" % result["command_pretty"])
    print("cwd: %s" % REPO_ROOT)
    print("out: %s   result: %s" % (out_dir, result_path))
    print("git: head=%s dirty=%s source_dirty=%s  tracked=%d untracked_analysis=%d untracked_other=%d"
          % (git0.get("head"), git0.get("dirty"), git0.get("source_dirty"),
             len(git0.get("dirty_tracked") or []),
             len(git0.get("dirty_untracked_analysis") or []),
             len(git0.get("dirty_untracked_other") or [])))
    print("=" * 100, flush=True)

    stop_signal = {"stop": False}
    try:
        for i in range(args.runs):
            run_no = len(result["runs"]) + 1
            run = execute_one(run_no, planned, args, out_dir, python_exe)
            result["runs"].append(run)
            result["runs_completed"] = len(result["runs"])
            result["updated_at"] = now_local()
            result["summary"] = summarize_runs(result["runs"])
            _atomic_write_json(result_path, result)
            print(format_row(run, planned), flush=True)
            if run["status"] == "interrupted":
                stop_signal["stop"] = True
                break
    except KeyboardInterrupt:
        stop_signal["stop"] = True
        print("\n收到 Ctrl-C：已中止循环（已完成的 run 已落盘）。", flush=True)
    finally:
        result["finished_at"] = now_local()
        result["summary"] = summarize_runs(result["runs"])
        if stop_signal["stop"] and len(result["runs"]) < planned:
            result["state"] = "interrupted"
        elif len(result["runs"]) >= planned:
            result["state"] = "finished"
        else:
            result["state"] = "stopped"
        result["git_at_end"] = git_snapshot()
        if result["git_at_end"].get("head") != (result.get("git_at_start") or {}).get("head"):
            result["notes"] = (result["notes"] + " ; " if result["notes"] else "") + (
                "HEAD changed during soak: %s -> %s"
                % ((result.get("git_at_start") or {}).get("head"),
                   result["git_at_end"].get("head")))
        result["updated_at"] = now_local()
        _atomic_write_json(result_path, result)
        print_final_table(result["runs"], planned)
        print("state=%s  result=%s" % (result["state"], result_path))

    if result["state"] == "interrupted":
        return 130
    s = result["summary"]
    return 0 if (s.get("non_ok", 1) == 0 and s.get("runs", 0) == planned) else 1


if __name__ == "__main__":
    sys.exit(main())
