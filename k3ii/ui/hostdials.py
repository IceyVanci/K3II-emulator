# -*- coding: utf-8 -*-
"""v23.0 独立虚拟前/后拨轮（纯逻辑；不碰 Tk、不碰固件/模拟器状态）。

两只拨轮各有：自己的目标参数（target）、读数（value）、指针位置（angle）。
  * 默认：前拨轮 → shutter（快门速度）、后拨轮 → aperture（光圈）。
  * 目标可循环 16 个宿主参数（PARAM_ORDER；另有 None=未指派，供曝光模式默认表用）；
    `assign`/`cycle_target` 只改『目标』，不改屏幕；`turn(dial, ±1)` 才 step 目标参数
    （若该拨轮目标正是 exposure_mode 且模式 changed，则随后按 E-Dial 默认表重套目标，同参数台路径）。
  * 两只拨轮互不影响目标（可指向同一参数，也可各自不同）；改目标不丢原参数值。
  * `reset_value(dial)` = 把该拨轮所控参数恢复手册示例（轮心命中点击，见 dial_center_hit）；`reset_target(s)` = 目标回默认。

诚实边界：全部是宿主演示。不是从机器读出的拨轮位置，也不是固件 e-dial 采样；
不写入检查点/镜像/引擎。K-3 II 的 A4 [E-Dial Programming] 只是目标默认的语义参考（见 docs 计划 v23.0 §3），
本模块的『任意 16 项均可指派』比手册的 8 个 e-dial 功能更宽，明确是宿主演示而非手册菜单复刻。
"""

from .hostparams import PARAM_ORDER, PARAM_SPECS

DIAL_ORDER = ("front", "rear")
DIAL_LABELS = {"front": "前拨轮", "rear": "后拨轮"}
DIAL_SHORT = {"front": "前", "rear": "后"}
# 宿主默认（不等于真机拨轮读数）：前→快门速度、后→光圈。
DIAL_DEFAULTS = {"front": "shutter", "rear": "aperture"}

# v23.0 M82（拉伸）：按 K-3 II 手册 A4 [E-Dial Programming] 的默认表做的**宿主简化**。
# 手册默认表（Q=前拨轮 / R=后拨轮；M=绿键，不在本轮假做）：
#   P: Q 快门 / R 光圈；Sv: Q 无 / R ISO；Tv: Q 快门 / R 无；Av: Q 无 / R 光圈；
#   TAv: Q 快门 / R 光圈；M: Q 快门 / R 光圈；B: Q 无 / R 光圈；X: Q 无 / R 光圈。
# 诚实边界：仅默认表（Program Shift / Program Line / 绿键 / Return to G mode 等语义不模拟），
# 且只影响宿主拨轮目标；不是固件 E-Dial 设置，不写检查点/镜像。
MODE_DIAL_DEFAULTS = {
    "P": {"front": "shutter", "rear": "aperture"},
    "Sv": {"front": None, "rear": "iso"},
    "Tv": {"front": "shutter", "rear": None},
    "Av": {"front": None, "rear": "aperture"},
    "TAv": {"front": "shutter", "rear": "aperture"},
    "M": {"front": "shutter", "rear": "aperture"},
    "B": {"front": None, "rear": "aperture"},
    "X": {"front": None, "rear": "aperture"},
}

# 目标循环的候选：16 个参数 + None（未指派，放最后）
TARGET_CYCLE = tuple(PARAM_ORDER) + (None,)

START_DEG = 135.0     # 指针 0% 位置：左下（屏幕坐标 y=sin；135° → down-left）
SWEEP_DEG = 270.0     # 顺时针 270°，50% 指正上


def dial_angle(index, count):
    """指针角度（度，屏幕坐标 y 向下）：0→135° 左下，0.5→270° 正上，1→405° 右下。"""
    if count <= 1:
        return START_DEG + SWEEP_DEG * 0.5
    f = max(0.0, min(1.0, float(index) / float(count - 1)))
    return START_DEG + SWEEP_DEG * f


# 拨轮 Canvas 固定 112×112、中心 (56,56)；只有落在轮心半径内的『点击』才触发重置。
DIAL_CENTER = (56, 56)
DIAL_CENTER_HIT_RADIUS = 20


def dial_center_hit(x, y, center=DIAL_CENTER, radius=DIAL_CENTER_HIT_RADIUS):
    """(x, y) 是否在拨轮轮心命中圆内（距离 <= radius；用于轮心点击=重置，不把外环/轮缘当轮心）。"""
    return (float(x) - float(center[0])) ** 2 + (float(y) - float(center[1])) ** 2 <= float(radius) ** 2


class HostDials:
    """两只独立宿主拨轮：各自 target/value/angle；共享同一个 HostParams。"""
    def __init__(self, params, targets=None):
        self.params = params
        self._target = dict(DIAL_DEFAULTS)
        for d, k in dict(targets or {}).items():
            self.assign(d, k)

    @staticmethod
    def _check_dial(dial):
        if dial not in DIAL_ORDER:
            raise KeyError(dial)

    def target(self, dial):
        self._check_dial(dial)
        return self._target[dial]

    def target_label(self, dial):
        k = self.target(dial)
        return "（未指派）" if k is None else PARAM_SPECS[k]["label"]

    def assign(self, dial, key):
        """把拨轮目标设为 key（16 个参数之一或 None）；返回是否变化。不 step 参数。"""
        self._check_dial(dial)
        if key is not None and key not in PARAM_SPECS:
            raise KeyError(key)
        old = self._target[dial]
        if old == key:
            return False
        self._target[dial] = key
        return True

    def cycle_target(self, dial, step=1):
        """目标在 TARGET_CYCLE（16 参数 + 未指派）里循环；返回新的 target。不 step 参数。"""
        self._check_dial(dial)
        i = TARGET_CYCLE.index(self._target[dial])
        self._target[dial] = TARGET_CYCLE[(i + int(step)) % len(TARGET_CYCLE)]
        return self._target[dial]

    def reset_target(self, dial):
        return self.assign(dial, DIAL_DEFAULTS[dial])

    def reset_targets(self):
        changed = False
        for d in DIAL_ORDER:
            changed = self.assign(d, DIAL_DEFAULTS[d]) or changed
        return changed

    def apply_mode_defaults(self, mode=None):
        """按当前曝光模式的 E-Dial 默认表（宿主简化）设置前/后目标；返回目标是否变化。"""
        if mode is None:
            mode = self.params.value("exposure_mode")
        m = MODE_DIAL_DEFAULTS.get(mode, DIAL_DEFAULTS)
        changed = False
        for d in DIAL_ORDER:
            changed = self.assign(d, m[d]) or changed
        return changed

    def turn(self, dial, delta):
        """把该拨轮转 delta 格（-1/+1 或整数）：只 step 它自己的 target 对应参数；返回 changed。

        若 target 正是 exposure_mode 且本次改了模式：随后按新模式的 E-Dial 默认表重套目标
        （与参数台 adjust_host_param('exposure_mode', …) 同一契约；review M1）。
        """
        k = self.target(dial)
        if k is None:
            return False
        changed = self.params.step(k, delta)
        if changed and k == "exposure_mode":
            self.apply_mode_defaults()
        return changed

    def reset_value(self, dial):
        """轮心点击：把该拨轮所控参数重置回手册示例（false=本来就在默认或未指派）。"""
        k = self.target(dial)
        if k is None:
            return False
        return self.params.reset_key(k)

    def rows(self):
        """给 Tk 拨轮控件的只读行：dial/label/target/target_label/value/changed/index/count/angle/can_prev/can_next。"""
        out = []
        for d in DIAL_ORDER:
            k = self._target[d]
            if k is None:
                out.append({"dial": d, "label": DIAL_LABELS[d], "short": DIAL_SHORT[d],
                            "target": None, "target_label": "（未指派）",
                            "value": "—", "changed": False, "index": 0, "count": 1,
                            "angle": dial_angle(0, 1), "can_prev": False, "can_next": False})
                continue
            spec = PARAM_SPECS[k]
            i = self.params.index(k)
            n = len(spec["values"])
            out.append({"dial": d, "label": DIAL_LABELS[d], "short": DIAL_SHORT[d],
                        "target": k, "target_label": spec["label"], "value": self.params.value(k),
                        "changed": self.params.is_changed(k), "index": i, "count": n,
                        "angle": dial_angle(i, n), "can_prev": i > 0, "can_next": i < n - 1})
        return tuple(out)
