"""
Mock 数据生成器模块
在独立 QThread 中生成交错数组数据，通过 Signal 安全传递给 GUI 线程。
严禁在此线程中直接操作任何 GUI 控件。
"""

import numpy as np
from PyQt6.QtCore import QThread, pyqtSignal

from src.config import (
    SAMPLE_RATE,
    UPDATE_INTERVAL_MS,
    NUM_CHANNELS,
    POINTS_PER_CHANNEL,
    WAVE_PARAMS,
)


class DataGenerator(QThread):
    """
    模拟数据生成器，运行在独立线程中。
    每 UPDATE_INTERVAL_MS 毫秒生成一包交错数组数据。

    交错数组格式: [v1_0, v2_0, v3_0, v4_0, v1_1, v2_1, v3_1, v4_1, ...]
    每包总长度: POINTS_PER_CHANNEL * NUM_CHANNELS
    """

    # 信号：传递 numpy 数组到 GUI 线程
    data_ready = pyqtSignal(np.ndarray)

    def __init__(self, device_count: int = 1, parent=None):
        super().__init__(parent)
        self._running = False
        self._device_count = max(1, device_count)
        self._packet_index = 0  # 数据包计数，用于生成连续时间轴

    @property
    def device_count(self) -> int:
        return self._device_count

    @device_count.setter
    def device_count(self, value: int):
        self._device_count = max(1, value)

    def run(self):
        """线程主循环：按固定间隔生成数据包"""
        self._running = True
        self._packet_index = 0

        while self._running:
            # 为每个模拟设备生成数据（压力测试场景）
            for _ in range(self._device_count):
                data = self._generate_interleaved_packet()
                # 通过信号安全传递数据到 GUI 线程
                self.data_ready.emit(data)

            self._packet_index += 1
            # 精确休眠，保持 10Hz 更新频率
            self.msleep(UPDATE_INTERVAL_MS)

    def stop(self):
        """安全停止数据生成"""
        self._running = False
        self.wait(2000)  # 等待线程结束，最多2秒

    def _generate_interleaved_packet(self) -> np.ndarray:
        """
        生成一包交错数组数据。

        时间轴基于 packet_index 连续递增，确保波形平滑过渡。
        返回: shape=(POINTS_PER_CHANNEL * NUM_CHANNELS,) 的一维数组
        """
        n = POINTS_PER_CHANNEL
        amp = WAVE_PARAMS["amplitude"]

        # 连续时间轴（秒），确保包与包之间波形连续
        t_start = self._packet_index * (UPDATE_INTERVAL_MS / 1000.0)
        t_end = t_start + (UPDATE_INTERVAL_MS / 1000.0)
        t = np.linspace(t_start, t_end, n, endpoint=False)

        # v1: 正弦波
        v1 = amp * np.sin(2 * np.pi * WAVE_PARAMS["sine_freq"] * t)

        # v2: 余弦波
        v2 = amp * np.cos(2 * np.pi * WAVE_PARAMS["cosine_freq"] * t)

        # v3: 三角波（使用 arcsin(sin()) 生成）
        v3 = amp * (2 / np.pi) * np.arcsin(
            np.sin(2 * np.pi * WAVE_PARAMS["triangle_freq"] * t)
        )

        # v4: 随机噪声
        v4 = WAVE_PARAMS["noise_amplitude"] * np.random.randn(n)

        # 构建交错数组: [v1_0, v2_0, v3_0, v4_0, v1_1, v2_1, ...]
        interleaved = np.empty(n * NUM_CHANNELS, dtype=np.float64)
        interleaved[0::4] = v1
        interleaved[1::4] = v2
        interleaved[2::4] = v3
        interleaved[3::4] = v4

        return interleaved
