"""
波形渲染核心模块
独立封装 PlotWidget 类，负责 4 通道波形的渲染、滚动、拆分。
与 main_window.py 完全解耦，仅通过公开方法接收数据。
"""

import numpy as np
import pyqtgraph as pg
from PyQt6.QtCore import Qt

from src.config import (
    CHANNEL_CONFIG,
    NUM_CHANNELS,
    POINTS_PER_CHANNEL,
    SCROLL_WINDOW_POINTS,
    SAMPLE_RATE,
    UPDATE_INTERVAL_MS,
    Y_AXIS_RANGE,
    THEME,
)


class PlotWidget(pg.PlotWidget):
    """
    多通道波形渲染控件。

    核心职责：
    1. 管理 4 条波形曲线的创建与更新
    2. 实现滚动波形模式（新数据右进，旧数据左出）
    3. 提供通道拆分、批量更新、重置接口

    扩展预留：
    - 通道显示/隐藏开关（通过 set_channel_visible）
    - Y轴范围手动调整（通过 set_y_range）
    """

    def __init__(self, parent=None):
        super().__init__(parent)

        # ---- 绘图区域样式配置 ----
        self.setBackground(THEME["bg_plot"])
        self.showGrid(x=True, y=True, alpha=0.3)
        self.setLabel("bottom", "时间（ms）", color=THEME["text_primary"])
        self.setLabel("left", "幅值", color=THEME["text_primary"])
        self.setYRange(*Y_AXIS_RANGE)

        # 网格线样式：浅色虚线
        grid_pen = pg.mkPen(color=THEME["grid_color"], width=1, style=Qt.PenStyle.DashLine)
        self.getPlotItem().getAxis("bottom").setPen(
            pg.mkPen(color=THEME["text_secondary"], width=1)
        )
        self.getPlotItem().getAxis("left").setPen(
            pg.mkPen(color=THEME["text_secondary"], width=1)
        )
        self.getPlotItem().getAxis("bottom").setTextPen(
            pg.mkPen(color=THEME["text_secondary"])
        )
        self.getPlotItem().getAxis("left").setTextPen(
            pg.mkPen(color=THEME["text_secondary"])
        )

        # ---- 图例 ----
        self._legend = self.addLegend(offset=(10, 10))
        self._legend.setLabelTextColor(THEME["text_primary"])

        # ---- 创建通道曲线 ----
        self._curves = []
        self._channel_visible = [True] * NUM_CHANNELS  # 通道可见性（预留扩展）

        for ch_cfg in CHANNEL_CONFIG:
            pen = pg.mkPen(color=ch_cfg["color"], width=ch_cfg["pen_width"])
            curve = self.plot([], [], pen=pen, name=ch_cfg["name"])
            self._curves.append(curve)

        # ---- 滚动缓冲区 ----
        # 每个通道维护独立的环形缓冲区
        self._buffers = [
            np.zeros(SCROLL_WINDOW_POINTS, dtype=np.float64)
            for _ in range(NUM_CHANNELS)
        ]
        self._write_pos = 0  # 当前写入位置
        self._total_points = 0  # 已写入的总点数

        # ---- 时间轴（毫秒） ----
        # X轴表示相对时间，单位 ms
        self._time_axis = np.linspace(
            0,
            SCROLL_WINDOW_POINTS / SAMPLE_RATE * 1000,
            SCROLL_WINDOW_POINTS,
            endpoint=False,
        )

    def split_interleaved_array(self, data_array: np.ndarray):
        """
        通道拆分：按步长4切片，适配交错数组 [v1,v2,v3,v4,v1,v2,v3,v4,...]

        Args:
            data_array: 交错数组，长度应为 POINTS_PER_CHANNEL * NUM_CHANNELS

        Returns:
            (v1, v2, v3, v4) 元组，每个元素为 numpy 数组
        """
        v1 = data_array[0::4]
        v2 = data_array[1::4]
        v3 = data_array[2::4]
        v4 = data_array[3::4]
        return v1, v2, v3, v4

    def update_waveform(self, v1, v2, v3, v4):
        """
        批量更新 4 个通道波形数据。

        使用 setData() 批量更新，避免卡顿。
        禁止替换为 for 循环逐点绘制，否则会导致严重性能问题。

        Args:
            v1, v2, v3, v4: 各通道数据数组，长度应为 POINTS_PER_CHANNEL
        """
        channels_data = [v1, v2, v3, v4]
        n = len(v1)

        # 将新数据写入环形缓冲区
        for i, data in enumerate(channels_data):
            if self._write_pos + n <= SCROLL_WINDOW_POINTS:
                # 未超出缓冲区，直接写入
                self._buffers[i][self._write_pos: self._write_pos + n] = data
            else:
                # 超出缓冲区，需要回绕
                overflow = (self._write_pos + n) - SCROLL_WINDOW_POINTS
                first_part = n - overflow
                self._buffers[i][self._write_pos: SCROLL_WINDOW_POINTS] = data[:first_part]
                self._buffers[i][0: overflow] = data[first_part:]

        self._write_pos = (self._write_pos + n) % SCROLL_WINDOW_POINTS
        self._total_points += n

        # 构建显示数据：从最旧到最新排列
        display_len = min(self._total_points, SCROLL_WINDOW_POINTS)

        if self._total_points < SCROLL_WINDOW_POINTS:
            # 缓冲区未满，只显示已有数据
            time_slice = self._time_axis[:display_len]
            for i, curve in enumerate(self._curves):
                if self._channel_visible[i]:
                    # 性能关键：使用 setData 批量更新，禁止逐点绘制
                    curve.setData(time_slice, self._buffers[i][:display_len])
        else:
            # 缓冲区已满，滚动显示
            # 从 write_pos 开始读取（最旧数据），到 write_pos 结束（最新数据）
            indices = np.arange(SCROLL_WINDOW_POINTS)
            ordered_indices = (indices + self._write_pos) % SCROLL_WINDOW_POINTS

            for i, curve in enumerate(self._curves):
                if self._channel_visible[i]:
                    ordered_data = self._buffers[i][ordered_indices]
                    # 性能关键：使用 setData 批量更新，禁止逐点绘制
                    curve.setData(self._time_axis, ordered_data)

    def on_data_received(self, data_array: np.ndarray):
        """
        数据接收入口：拆分交错数组并更新波形。
        此方法应由信号槽连接调用，确保在 GUI 线程中执行。
        """
        v1, v2, v3, v4 = self.split_interleaved_array(data_array)
        self.update_waveform(v1, v2, v3, v4)

    def reset_waveform(self):
        """停止时清空波形、重置状态"""
        for i in range(NUM_CHANNELS):
            self._buffers[i][:] = 0
            self._curves[i].setData([], [])
        self._write_pos = 0
        self._total_points = 0

    # ============================================================
    # 扩展接口（预留）
    # ============================================================

    def set_channel_visible(self, channel_index: int, visible: bool):
        """
        设置指定通道的可见性。
        预留接口，供后续添加通道开关复选框时使用。

        Args:
            channel_index: 通道索引 (0-3)
            visible: 是否可见
        """
        if 0 <= channel_index < NUM_CHANNELS:
            self._channel_visible[channel_index] = visible
            self._curves[channel_index].setVisible(visible)

    def set_y_range(self, y_min: float, y_max: float):
        """
        手动设置 Y 轴范围。
        预留接口，适配后续不同场景的数据范围。

        Args:
            y_min: Y轴最小值
            y_max: Y轴最大值
        """
        self.setYRange(y_min, y_max)
