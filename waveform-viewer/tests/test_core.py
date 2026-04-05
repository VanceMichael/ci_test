"""
单元测试模块
测试核心功能：数据生成、通道拆分、缓冲区管理
"""

import numpy as np
import pytest

from src.config import (
    NUM_CHANNELS,
    POINTS_PER_CHANNEL,
    SCROLL_WINDOW_POINTS,
    WAVE_PARAMS,
)


class TestConfig:
    """测试配置常量"""

    def test_num_channels(self):
        assert NUM_CHANNELS == 4

    def test_points_per_channel(self):
        assert POINTS_PER_CHANNEL > 0

    def test_scroll_window_points(self):
        assert SCROLL_WINDOW_POINTS >= POINTS_PER_CHANNEL

    def test_wave_params(self):
        assert WAVE_PARAMS["amplitude"] > 0
        assert WAVE_PARAMS["sine_freq"] > 0


class TestDataOperations:
    """测试数据操作核心逻辑"""

    def generate_test_interleaved(self, packet_index: int = 0) -> np.ndarray:
        """生成测试用交错数组（复刻 DataGenerator 逻辑）"""
        n = POINTS_PER_CHANNEL
        amp = WAVE_PARAMS["amplitude"]
        t = np.linspace(0, 0.1, n, endpoint=False)

        v1 = amp * np.sin(2 * np.pi * WAVE_PARAMS["sine_freq"] * t)
        v2 = amp * np.cos(2 * np.pi * WAVE_PARAMS["cosine_freq"] * t)
        v3 = amp * (2 / np.pi) * np.arcsin(
            np.sin(2 * np.pi * WAVE_PARAMS["triangle_freq"] * t)
        )
        v4 = WAVE_PARAMS["noise_amplitude"] * np.random.randn(n)

        interleaved = np.empty(n * NUM_CHANNELS, dtype=np.float64)
        interleaved[0::4] = v1
        interleaved[1::4] = v2
        interleaved[2::4] = v3
        interleaved[3::4] = v4
        return interleaved, v1, v2, v3, v4

    def split_interleaved_array(self, data_array: np.ndarray):
        """通道拆分逻辑（复刻 PlotWidget）"""
        return data_array[0::4], data_array[1::4], data_array[2::4], data_array[3::4]

    def test_interleaved_array_shape(self):
        """测试交错数组形状正确"""
        interleaved, _, _, _, _ = self.generate_test_interleaved()
        expected_length = POINTS_PER_CHANNEL * NUM_CHANNELS
        assert len(interleaved) == expected_length
        assert interleaved.dtype == np.float64

    def test_split_interleaved_array(self):
        """测试通道拆分逻辑正确"""
        interleaved, v1_orig, v2_orig, v3_orig, v4_orig = self.generate_test_interleaved()
        v1, v2, v3, v4 = self.split_interleaved_array(interleaved)

        assert len(v1) == POINTS_PER_CHANNEL
        assert len(v2) == POINTS_PER_CHANNEL
        assert len(v3) == POINTS_PER_CHANNEL
        assert len(v4) == POINTS_PER_CHANNEL

        np.testing.assert_array_almost_equal(v1, v1_orig)
        np.testing.assert_array_almost_equal(v2, v2_orig)
        np.testing.assert_array_almost_equal(v3, v3_orig)

    def test_interleaved_pattern(self):
        """测试交错数组的排列模式"""
        n = 4
        interleaved = np.empty(n * NUM_CHANNELS, dtype=np.float64)
        v1_test = np.array([1.0, 2.0, 3.0, 4.0])
        v2_test = np.array([10.0, 20.0, 30.0, 40.0])
        v3_test = np.array([100.0, 200.0, 300.0, 400.0])
        v4_test = np.array([1000.0, 2000.0, 3000.0, 4000.0])

        interleaved[0::4] = v1_test
        interleaved[1::4] = v2_test
        interleaved[2::4] = v3_test
        interleaved[3::4] = v4_test

        expected = np.array([
            1.0, 10.0, 100.0, 1000.0,
            2.0, 20.0, 200.0, 2000.0,
            3.0, 30.0, 300.0, 3000.0,
            4.0, 40.0, 400.0, 4000.0,
        ])
        np.testing.assert_array_equal(interleaved, expected)

        v1, v2, v3, v4 = self.split_interleaved_array(interleaved)
        np.testing.assert_array_equal(v1, v1_test)
        np.testing.assert_array_equal(v2, v2_test)
        np.testing.assert_array_equal(v3, v3_test)
        np.testing.assert_array_equal(v4, v4_test)


class TestRingBuffer:
    """测试环形缓冲区逻辑"""

    def test_ring_buffer_wrap_around(self):
        """测试缓冲区回绕逻辑"""
        buffer_size = 10
        buffer = np.zeros(buffer_size, dtype=np.float64)
        write_pos = 0

        data1 = np.array([1.0, 2.0, 3.0, 4.0])
        n = len(data1)

        if write_pos + n <= buffer_size:
            buffer[write_pos: write_pos + n] = data1
        write_pos = (write_pos + n) % buffer_size

        np.testing.assert_array_equal(buffer[:4], data1)
        assert write_pos == 4

        data2 = np.array([5.0, 6.0, 7.0, 8.0, 9.0, 10.0, 11.0])
        n2 = len(data2)

        if write_pos + n2 <= buffer_size:
            buffer[write_pos: write_pos + n2] = data2
        else:
            overflow = (write_pos + n2) - buffer_size
            first_part = n2 - overflow
            buffer[write_pos: buffer_size] = data2[:first_part]
            buffer[0: overflow] = data2[first_part:]

        write_pos = (write_pos + n2) % buffer_size

        expected = np.array([10.0, 11.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 1.0])
        np.testing.assert_array_equal(buffer, expected)
        assert write_pos == 1

    def test_ring_buffer_ordered_read(self):
        """测试从环形缓冲区按顺序读取数据"""
        buffer_size = 8
        buffer = np.array([5.0, 6.0, 7.0, 8.0, 1.0, 2.0, 3.0, 4.0])
        write_pos = 4

        indices = np.arange(buffer_size)
        ordered_indices = (indices + write_pos) % buffer_size
        ordered_data = buffer[ordered_indices]

        expected = np.array([1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0])
        np.testing.assert_array_equal(ordered_data, expected)
