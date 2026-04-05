"""
压力测试脚本（无头模式）
验证数据生成与通道拆分在高负载下的性能表现。
不依赖 GUI，可在 CI 或服务器环境运行。

用法:
    python -m tests.stress_test [--devices 10] [--duration 300]
"""

import argparse
import logging
import os
import platform
import time

import numpy as np
import psutil

from src.config import (
    NUM_CHANNELS,
    POINTS_PER_CHANNEL,
    SAMPLE_RATE,
    UPDATE_INTERVAL_MS,
    WAVE_PARAMS,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("stress_test")


def generate_interleaved_packet(packet_index: int) -> np.ndarray:
    """复刻 DataGenerator 的数据生成逻辑"""
    n = POINTS_PER_CHANNEL
    amp = WAVE_PARAMS["amplitude"]
    t_start = packet_index * (UPDATE_INTERVAL_MS / 1000.0)
    t_end = t_start + (UPDATE_INTERVAL_MS / 1000.0)
    t = np.linspace(t_start, t_end, n, endpoint=False)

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
    return interleaved


def split_interleaved_array(data_array: np.ndarray):
    """复刻 PlotWidget 的通道拆分逻辑"""
    return data_array[0::4], data_array[1::4], data_array[2::4], data_array[3::4]


def run_stress_test(device_count: int, duration_sec: int):
    """
    执行压力测试，模拟 GUI 场景下的数据生成与处理负载。

    Args:
        device_count: 模拟设备数量
        duration_sec: 测试持续时间（秒）
    """
    process = psutil.Process(os.getpid())
    cpu_samples = []
    mem_samples = []
    packet_times = []

    total_packets = 0
    errors = 0

    logger.info("=" * 60)
    logger.info("  多通道波形可视化系统 - 压力测试")
    logger.info("=" * 60)
    logger.info("系统信息: %s %s", platform.system(), platform.machine())
    logger.info("Python: %s", platform.python_version())
    logger.info("模拟设备数: %d", device_count)
    logger.info("测试时长: %d 秒 (%s)",
                duration_sec,
                f"{duration_sec // 60}分{duration_sec % 60}秒")
    logger.info("采样率: %d kHz", SAMPLE_RATE // 1000)
    logger.info("每包每通道点数: %d", POINTS_PER_CHANNEL)
    logger.info("更新频率: %d Hz", 1000 // UPDATE_INTERVAL_MS)
    logger.info("-" * 60)

    # 滚动缓冲区（模拟 PlotWidget 的内存占用）
    scroll_window = POINTS_PER_CHANNEL * 5  # 模拟 5 包窗口
    buffers = [
        np.zeros(scroll_window, dtype=np.float64)
        for _ in range(NUM_CHANNELS)
    ]
    write_pos = 0

    start_time = time.time()
    last_report_time = start_time
    packet_index = 0

    while True:
        elapsed = time.time() - start_time
        if elapsed >= duration_sec:
            break

        loop_start = time.time()

        # 模拟每个 100ms 周期内的工作量
        for _ in range(device_count):
            # 1. 生成数据
            data = generate_interleaved_packet(packet_index)

            # 2. 拆分通道
            v1, v2, v3, v4 = split_interleaved_array(data)

            # 3. 验证通道数据完整性
            for ch_idx, ch_data in enumerate([v1, v2, v3, v4]):
                if len(ch_data) != POINTS_PER_CHANNEL:
                    errors += 1
                    logger.error(
                        "通道 %d 数据长度异常: 期望 %d, 实际 %d",
                        ch_idx + 1, POINTS_PER_CHANNEL, len(ch_data),
                    )

            # 4. 模拟写入环形缓冲区（等效 update_waveform 的内存操作）
            n = len(v1)
            channels = [v1, v2, v3, v4]
            for i, ch in enumerate(channels):
                if write_pos + n <= scroll_window:
                    buffers[i][write_pos: write_pos + n] = ch
                else:
                    overflow = (write_pos + n) - scroll_window
                    first = n - overflow
                    buffers[i][write_pos: scroll_window] = ch[:first]
                    buffers[i][0: overflow] = ch[first:]

            write_pos = (write_pos + n) % scroll_window
            total_packets += 1

        packet_index += 1
        loop_elapsed = time.time() - loop_start
        packet_times.append(loop_elapsed * 1000)  # 转为 ms

        # 采集 CPU 和内存
        cpu_pct = process.cpu_percent(interval=None)
        mem_info = process.memory_info()
        cpu_samples.append(cpu_pct)
        mem_samples.append(mem_info.rss / (1024 * 1024))  # MB

        # 每 30 秒输出一次中间报告
        if time.time() - last_report_time >= 30:
            last_report_time = time.time()
            recent_cpu = cpu_samples[-30:] if len(cpu_samples) >= 30 else cpu_samples
            logger.info(
                "[%3.0fs] 已处理 %d 包 | CPU: %.1f%% (近30s均值) | 内存: %.1f MB",
                elapsed, total_packets,
                np.mean(recent_cpu),
                mem_samples[-1],
            )

        # 模拟 10Hz 节奏（扣除处理耗时）
        sleep_time = (UPDATE_INTERVAL_MS / 1000.0) - loop_elapsed
        if sleep_time > 0:
            time.sleep(sleep_time)

    # ============================================================
    # 生成测试报告
    # ============================================================
    total_elapsed = time.time() - start_time
    cpu_arr = np.array(cpu_samples)
    mem_arr = np.array(mem_samples)
    pkt_arr = np.array(packet_times)

    cpu_mean = np.mean(cpu_arr) if len(cpu_arr) > 0 else 0
    cpu_max = np.max(cpu_arr) if len(cpu_arr) > 0 else 0
    cpu_p95 = np.percentile(cpu_arr, 95) if len(cpu_arr) > 0 else 0
    mem_mean = np.mean(mem_arr) if len(mem_arr) > 0 else 0
    mem_max = np.max(mem_arr) if len(mem_arr) > 0 else 0
    pkt_mean = np.mean(pkt_arr) if len(pkt_arr) > 0 else 0
    pkt_max = np.max(pkt_arr) if len(pkt_arr) > 0 else 0
    pkt_p95 = np.percentile(pkt_arr, 95) if len(pkt_arr) > 0 else 0

    # 判定是否通过
    cpu_pass = cpu_mean <= 70.0
    no_errors = errors == 0
    latency_pass = pkt_p95 < UPDATE_INTERVAL_MS  # 95分位处理耗时 < 100ms
    all_pass = cpu_pass and no_errors and latency_pass

    report = f"""
{'=' * 60}
  压力测试报告
{'=' * 60}

测试参数:
  模拟设备数:     {device_count}
  测试时长:       {total_elapsed:.1f}s ({total_elapsed / 60:.1f} 分钟)
  总数据包数:     {total_packets}
  数据完整性错误: {errors}

CPU 使用率:
  平均值:   {cpu_mean:.1f}%
  最大值:   {cpu_max:.1f}%
  P95:      {cpu_p95:.1f}%
  验收标准: ≤70%  →  {'✅ PASS' if cpu_pass else '❌ FAIL'}

内存占用:
  平均值:   {mem_mean:.1f} MB
  最大值:   {mem_max:.1f} MB

每周期处理耗时:
  平均值:   {pkt_mean:.2f} ms
  最大值:   {pkt_max:.2f} ms
  P95:      {pkt_p95:.2f} ms
  预算:     {UPDATE_INTERVAL_MS} ms  →  {'✅ PASS' if latency_pass else '❌ FAIL'}

{'=' * 60}
  综合结果: {'✅ ALL PASS' if all_pass else '❌ FAIL'}
{'=' * 60}
"""
    logger.info(report)

    # 写入结果文件
    report_path = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "tests",
        "stress_test_report.txt",
    )
    with open(report_path, "w", encoding="utf-8") as f:
        f.write(report)
    logger.info("报告已保存至: %s", report_path)

    return all_pass


def main():
    parser = argparse.ArgumentParser(description="多通道波形可视化系统 - 压力测试")
    parser.add_argument(
        "--devices", type=int, default=10,
        help="模拟设备数量（默认: 10）",
    )
    parser.add_argument(
        "--duration", type=int, default=300,
        help="测试持续时间/秒（默认: 300 = 5分钟）",
    )
    args = parser.parse_args()

    success = run_stress_test(args.devices, args.duration)
    exit(0 if success else 1)


if __name__ == "__main__":
    main()
