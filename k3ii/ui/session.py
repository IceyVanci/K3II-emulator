# -*- coding: utf-8 -*-
"""模拟器会话：**唯一所有权在工作线程**，UI 线程只投递命令。

为什么这样设计：
  * Unicorn 的 `Uc` 不支持并发访问，两个线程同时跑会崩；
  * Tk 的主循环必须留在主线程；
  * 所以把「谁能碰 Cpu」收敛成一个工作线程，其它线程只能 submit 命令、等结果。

对外 API（全部线程安全）：
  session.start() / session.close()
  session.boot(kind="checkpoint"|"cold")   -> dict  启动并返回状态
  session.run(ins)                          -> dict  推进 N 条并返回状态
  session.state()                           -> dict  只读查询
  session.call(fn, *args)                   -> 任意在工作线程里执行的任务

测试友好：`machine_factory` 可注入假机器，因此这层不需要镜像/检查点也能单测。
"""

import os
import pathlib
import queue
import threading
import weakref
import atexit
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
DEFAULT_IMAGE = ROOT / "_analysis" / "p0_image.bin"
DEFAULT_CKPT = ROOT / "_checkpoints" / "boot.k3s"


class SessionError(RuntimeError):
    """会话层的可预期错误（缺文件、未启动、线程已死）。"""


# 【E49 兜底】所有活着的会话在这里登记；解释器退出时统一置停止标志并尝试 join。
# 这样即使某个脚本忘了 close()，也不会出现"uc_close 释放时工作线程还在 emu_start"的竞争。
_LIVE = weakref.WeakSet()


@atexit.register
def _stop_live_sessions():
    for s in list(_LIVE):
        try:
            s.close(timeout=1.0)
        except Exception:
            pass


def hard_exit_if_thread_alive(session, _exit=os._exit):
    """E49 公共兜底（2026-12-16 从 run_ui._close_session 提出；app.close 共用）。

    session.close() 之后若工作线程仍卡在 emu_start 里（thread_alive_after_close=True），
    就 flush 后直接 os._exit(0) 跳过解释器 finalize（CPython 会 uc_close → 0xC0000005，E49）。
    返回 True = 已走兜底（调用方不会返回）；False = 线程已停，可正常继续。
    """
    if not getattr(session, "thread_alive_after_close", False):
        return False
    try:
        sys.stdout.flush()
        sys.stderr.flush()
    except Exception:
        pass
    _exit(0)
    return True


def describe(machine):
    """把机器状态读成 UI 友好的字典（鸭子类型：假机器也能用）。"""
    router = getattr(machine, "router", None)
    devices = list(getattr(router, "devices", []) or [])
    console = ""
    for dev in devices:
        if hasattr(dev, "get_text"):
            try:
                console = dev.get_text() or ""
            except Exception:
                console = ""
            break
    frames = None
    for dev in devices:
        if hasattr(dev, "frames"):
            try:
                frames = len(dev.frames)
            except Exception:
                frames = None
            break
    st = {
        "ins": getattr(machine, "ins", None),
        "ticks": getattr(machine, "timer_ticks", None),
        "stop": getattr(machine, "_stop_reason", "") or "",
        "console": console,
        "devices": len(devices),
        "frames": frames,
    }
    # R03：把固件自己记的数也读出来（tick 字段 / 按键状态 byte5）。读不到就不放键。
    try:
        from ..host import fwstate
        st.update(fwstate.describe_extra(machine))
    except Exception:
        pass
    return st


def load_checkpoint_machine(image_path=None, ckpt_path=None, resume_ins=200_000):
    """从检查点恢复（严格模式 + 设备 + 定时器开），并推进一小段让任务稳定。"""
    from ..engine import snapshot as S
    image_path = DEFAULT_IMAGE if image_path is None else image_path
    ckpt_path = DEFAULT_CKPT if ckpt_path is None else ckpt_path
    image_path = str(image_path)
    ckpt_path = str(ckpt_path)
    if not os.path.exists(image_path):
        raise SessionError("缺少镜像：%s" % image_path)
    if not os.path.exists(ckpt_path):
        raise SessionError("缺少检查点：%s（python _analysis/make_checkpoint.py 生成）" % ckpt_path)
    with open(image_path, "rb") as f:
        image = f.read()
    cpu, _ = S.restore(image, S.read(ckpt_path), mode="strict", with_devices=True)
    cpu.timer_enable = True
    cpu._stop_reason = ""
    cpu.resume(cpu.ins + int(resume_ins))
    return cpu


def load_cold_machine(image_path=None, max_ins=3_600_000):
    """冷启动到冻结基线（不需要检查点）。"""
    from ..engine.cpu import Cpu
    image_path = str(DEFAULT_IMAGE if image_path is None else image_path)
    if not os.path.exists(image_path):
        raise SessionError("缺少镜像：%s" % image_path)
    with open(image_path, "rb") as f:
        image = f.read()
    cpu = Cpu(image, mode="strict", with_devices=True)
    cpu.timer_enable = True
    cpu._stop_reason = ""
    cpu.run(entry=0x02000200, max_ins=int(max_ins))
    return cpu


def advance(machine, ins):
    """把机器推进 ins 条（绝对值语义由 Cpu.resume 负责）。"""
    target = int(machine.ins) + int(ins)
    resume = getattr(machine, "resume", None)
    if callable(resume):
        return resume(target)
    return machine.run(max_ins=target)


class EmulatorSession:
    """拥有唯一一个机器实例的工作线程 + 命令队列。"""

    def __init__(self, machine_factory=None):
        self._machine_factory = machine_factory
        self._machine = None
        self._q = queue.Queue()
        self._thread = None
        self._closed = False
        self._boot_kind = None
        # 【E49 修复】可协作的停止标志：close() 置位后，run 在下一个分片边界返回，
        # 这样工作线程能真正 join 成功；否则解释器退出时 finalize 会释放仍在 emu_start 里的 Uc
        # （2026-12-14 已用 minidump 复现：unicorn.dll 读已释放地址 → 0xC0000005）。
        self._stop = threading.Event()
        self.thread_alive_after_close = False
        self.last_run_error = None   # v34.1：最近一次 run 的 uc-error（UI 用来停自动刷新并显示；不改变引擎状态）
        _LIVE.add(self)

    # ---- 生命周期 ------------------------------------------------
    def start(self):
        """启动工作线程（幂等）。"""
        if self._closed:
            raise SessionError("会话已关闭")
        if self._thread is not None and self._thread.is_alive():
            return self
        self._stop.clear()
        self._thread = threading.Thread(target=self._loop, name="k3ii-session", daemon=True)
        self._thread.start()
        return self

    def close(self, timeout=5.0):
        """关闭工作线程（幂等）。"""
        if self._thread is None:
            self._closed = True
            return
        if self._closed and not self._thread.is_alive():
            self.thread_alive_after_close = False
            return
        self._closed = True
        self._stop.set()                 # 让长 run 在分片边界返回
        self._q.put(None)
        self._thread.join(timeout)
        self.thread_alive_after_close = self._thread.is_alive()

    def __enter__(self):
        return self.start()

    def __exit__(self, *exc):
        self.close()
        return False

    @property
    def booted(self):
        return self._machine is not None

    @property
    def boot_kind(self):
        return self._boot_kind

    # ---- 工作线程 ------------------------------------------------
    def _loop(self):
        while True:
            item = self._q.get()
            if item is None:
                break
            fn, args, kwargs, box = item
            try:
                box["result"] = fn(*args, **kwargs)
            except BaseException as exc:      # 传回主线程再抛
                box["error"] = exc
            finally:
                box["done"].set()

    def _run_in_worker(self, fn, *args, **kwargs):
        """把 fn 投递到工作线程执行并等待结果（异常原样抛回调用方）。"""
        if self._closed:
            raise SessionError("会话已关闭")
        self.start()
        box = {"done": threading.Event(), "result": None, "error": None}
        self._q.put((fn, args, kwargs, box))
        box["done"].wait()
        if box["error"] is not None:
            raise box["error"]
        return box["result"]

    def call(self, fn, *args, **kwargs):
        """在模拟器线程里执行任意任务（UI 侧扩展点）。"""
        return self._run_in_worker(fn, *args, **kwargs)

    # ---- 命令 ----------------------------------------------------
    def boot(self, kind="checkpoint"):
        """加载机器：checkpoint（需检查点）或 cold（冷启动到基线）。"""
        if kind not in ("checkpoint", "cold"):
            raise SessionError("未知启动方式：%r" % (kind,))
        self.start()
        machine = self._run_in_worker(self._boot_worker, kind)
        self._machine = machine
        self._boot_kind = kind
        return describe(machine)

    def _boot_worker(self, kind):
        if self._machine_factory is not None:
            return self._machine_factory()
        if kind == "checkpoint":
            return load_checkpoint_machine()
        return load_cold_machine()

    def run(self, ins):
        """推进 ins 条指令，返回新状态。"""
        if self._machine is None:
            raise SessionError("尚未 boot()")
        self.last_run_error = None
        return self._run_in_worker(self._run_worker, int(ins))

    def _run_worker(self, ins):
        self._machine._stop_reason = ""
        # 分片推进：close() 的停止标志最多在一个分片后被看到（默认 10 万条 ≈ 0.1–0.3 s）
        target = int(self._machine.ins) + int(ins)
        while int(self._machine.ins) < target:
            if self._stop.is_set():
                break
            step = min(self.RUN_CHUNK, target - int(self._machine.ins))
            if step <= 0:
                break
            result = advance(self._machine, step)
            # v34.1：advance 若以 uc-error 收场（如 Invalid instruction），**不能**再继续逐条补到
            # target：Cpu.run 已把 stop 置为 uc-error、试图重试同一条无效指令时每轮只前进 0/1 条，
            # 100k 次循环会把 UI worker 卡住数分钟（--auto 下「MENU 进子菜单后卡死」的根因）。
            # 立即返回；自动刷新侧读取 last_run_error 后停止并提示，宿主按键/菜单仍可操作。
            if isinstance(result, dict) and (result.get("error") or result.get("stop_reason") == "uc-error"):
                self.last_run_error = str(result.get("error") or "uc-error")
                break
        return describe(self._machine)

    RUN_CHUNK = 100_000

    def state(self):
        """只读查询（也走工作线程，保证绝不与 run 并发）。"""
        if self._machine is None:
            raise SessionError("尚未 boot()")
        return self._run_in_worker(describe, self._machine)

    def machine(self):
        """返回机器对象的引用（**只允许在工作线程里用**，见 call()）。"""
        return self._machine
