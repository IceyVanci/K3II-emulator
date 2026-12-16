# -*- coding: utf-8 -*-
"""虚拟按键 → 固件自己的折叠代码（A3）。

分工：
  * `k3ii/host/keypad.py` 负责「造对象 + 设电平 + 调固件函数」，但它**直接操作 Cpu**；
  * 本模块负责把那些操作**全部搬到会话线程**里执行（`session.call`），UI 线程不碰 Cpu。

约定：
  * 极性沿用 keypad：**低电平 = 按下**；
  * `fold(mode)` 只支持两条已验证的快路径（mode 2 -> 0x91，mode 3 -> 0x42）；
  * 直读键里只有 KEY91→mode 2、S1→mode 3 这两条已验证快路径（DIRECT_KEY_MODES）；
    其余直读键不拿别的 mode 冒充折叠（m46）；
  * 矩阵导航键（4WOK/4WL/4WR/4WU/4WD）走固件自己的采样 0x0209BFE8（tap_matrix；m46），
    读回 press/release 边沿；采样不改 13 字节状态、不置 dirty；
  * 13 字节状态的位表来自 keypad 的实测常量，不在这里重新猜。
"""

from ..host import keypad as kp

STATUS_LEN = kp.STATUS_LEN
BIT_TABLE = {
    "AF": kp.BIT_AF,
    "S2": kp.BIT_S2,
    "S1": kp.BIT_S1,
    "KEY8F": kp.BIT_8F,
    "KEY90": kp.BIT_90,
    "KEY91": kp.BIT_91,
}

# 直读键 → 已接通的固件折叠快路径（实测：mode 2 只更新 0x91→byte5.bit7；
# mode 3 只更新 0x42→byte5.bit4）。其余 4 个直读键（AF/S2/DISP/MENU）没有已验证的快路径：
# m45 之前 UI 一律 tap(name, 2)，那只会反复折算 0x91，不改变其它键自己的位（m46 改正）。
DIRECT_KEY_MODES = {"KEY91": 2, "S1": 3}


def decode_status(status):
    """把 13 字节状态解成 {键名: 0/1}（位表见 keypad.BIT_*）。"""
    data = bytes(status)
    if len(data) < STATUS_LEN:
        raise ValueError("状态长度不足：%d < %d" % (len(data), STATUS_LEN))
    out = {}
    for name, (_rid, byte, bit) in BIT_TABLE.items():
        out[name] = (data[byte] >> bit) & 1
    return out


class InputBridge:
    """把 UI 的按键动作变成「在会话线程里执行固件折叠」。"""

    def __init__(self, session, pad_factory=None):
        self.session = session
        self._pad_factory = pad_factory or (lambda machine: kp.KeyPad(machine))
        self._pad = None
        self.presses = 0
        self.folds = 0
        self.samples = 0
        # 折叠是「可破坏性」操作：它会跑固件自己的 CSwitchService，
        # 跑完调度器会停在一个不再派发任务的状态（实测：之后再投递显示事件，
        # 任务虽然被置为 ready，但永远不会被调度到，pump 命中 0）。
        # 处理办法见 ensure_clean()。
        self.dirty = False

    # ---- 只能在工作线程里调用 -------------------------------------
    def _pad_in_worker(self):
        if self._pad is None:
            machine = self.session.machine()
            if machine is None:
                raise RuntimeError("会话还没有机器；先 session.boot()")
            self._pad = self._pad_factory(machine)
        return self._pad

    def _press_worker(self, name, pressed):
        if name not in kp.KEYS:
            raise KeyError("未知按键 %r；可用 %s" % (name, sorted(kp.KEYS)))
        pad = self._pad_in_worker()
        pad.press(name, pressed)
        self.presses += 1
        return {"name": name, "pressed": bool(pressed),
                "pressed_now": pad.pressed(name)}

    def _release_all_worker(self):
        pad = self._pad_in_worker()
        pad.release_all()
        return {"released": sorted(kp.KEYS)}

    def _status_worker(self):
        pad = self._pad_in_worker()
        raw = pad.status()
        return {"raw": list(raw), "bits": decode_status(raw)}

    def _fold_worker(self, mode):
        pad = self._pad_in_worker()
        res = pad.collapse(mode)
        self.folds += 1
        self.dirty = True
        res = dict(res)
        res["status"] = list(res.get("status") or b"")
        res["bits"] = decode_status(res["status"])
        return res

    def _tap_worker(self, name, mode):
        pad = self._pad_in_worker()
        pad.press(name, True)
        down = pad.collapse(mode)
        pad.press(name, False)
        up = pad.collapse(mode)
        self.presses += 2
        self.folds += 2
        self.dirty = True
        return {"name": name, "mode": mode,
                "down_bit": down.get("bit"), "up_bit": up.get("bit"),
                "down_status": list(down.get("status") or b""),
                "up_status": list(up.get("status") or b"")}

    def _matrix_tap_worker(self, name):
        """矩阵导航键一次「按下→松开」：位图送固件自己的采样 0x0209BFE8，读回边沿。

        与 tap() 的区别：矩阵键不走 CSwitchService 折叠，而是让固件 CMatrixSwitchService
        做边沿检测（0x010026D8 桩返回位图，KeyPad.set_buttons 提供）。先采一遍 0 基线，
        再置位采样（应报 press），再清 0 采样（应报 release）。不写 13 字节状态、不置 dirty。
        """
        if name not in kp.MATRIX_KEYS:
            raise KeyError("未知矩阵键 %r；可用 %s" % (name, sorted(kp.MATRIX_KEYS)))
        pad = self._pad_in_worker()
        group, bit = kp.MATRIX_KEYS[name]
        mask = 1 << bit
        pad.set_buttons(0, group=group)
        base = pad.sample(group)
        pad.set_buttons(mask, group=group)
        down = pad.sample(group)
        pad.set_buttons(0, group=group)
        up = pad.sample(group)
        self.presses += 2
        self.samples += 3
        keep = lambda s: {k: s.get(k) for k in
                          ("current", "press", "release", "change", "returned", "mask")}
        return {"kind": "matrix", "name": name, "group": group, "bit": bit, "mask": mask,
                "baseline": keep(base), "down": keep(down), "up": keep(up)}

    # ---- 对外（线程安全） -----------------------------------------
    def press(self, name, pressed=True):
        return self.session.call(self._press_worker, name, bool(pressed))

    def release_all(self):
        return self.session.call(self._release_all_worker)

    def status(self):
        return self.session.call(self._status_worker)

    def fold(self, mode=2):
        return self.session.call(self._fold_worker, int(mode))

    def tap(self, name, mode=2):
        return self.session.call(self._tap_worker, name, int(mode))

    def tap_matrix(self, name):
        "矩阵导航键（4WOK/4WL/4WR/4WU/4WD）：走固件采样（见 _matrix_tap_worker）。"
        return self.session.call(self._matrix_tap_worker, name)

    def keys(self):
        return sorted(kp.KEYS)

    # ---- 破坏性操作的善后 -----------------------------------------
    def _clear_pad_worker(self):
        self._pad = None
        return {"cleared": True}

    def ensure_clean(self):
        """若跑过折叠，就用检查点把机器恢复到干净状态（约 1.4 s）。

        注意：`session.boot()` 必须由**调用线程**发起（它自己会投递到 worker），
        不能在 worker 里调用，否则会自锁。所以这里分两步：先清 pad，再由本线程 boot。

        为什么必须这么做：折叠会让调度器不再派发任务（原因未查到，已记录在案），
        而抓帧/继续运行都依赖任务调度。UI 侧应当在**抓帧前**调用一次，
        这样多次按键只在最后付一次恢复代价。
        """
        if not self.dirty:
            return {"recovered": False}
        self.session.call(self._clear_pad_worker)
        self.session.boot("checkpoint")
        self.dirty = False
        return {"recovered": True}
