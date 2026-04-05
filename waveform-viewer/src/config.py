"""
全局配置模块
集中管理颜色、采样率、通道信息等可扩展配置项
"""

# ============================================================
# 采样与数据配置
# ============================================================
SAMPLE_RATE = 50000          # 采样率 50kHz（每通道）
UPDATE_INTERVAL_MS = 100     # 数据包更新间隔 100ms（10Hz）
NUM_CHANNELS = 4             # 通道数量
POINTS_PER_CHANNEL = SAMPLE_RATE // (1000 // UPDATE_INTERVAL_MS)  # 每包每通道点数: 5000

# 滚动窗口：显示最近 N 个数据包的数据（控制X轴可见范围）
# ┌─────────────────────────────────────────────────────────┐
# │ X 轴范围策略说明：                                        │
# │  - 设为 1 → 严格 0~100ms 窗口，贴合单包周期               │
# │  - 设为 5 → 500ms 窗口，波形趋势更易观测                  │
# │  - 设为 10 → 1000ms 窗口，适合低频信号全貌观察             │
# │ 默认值 1 对应需求文档要求的 0~100ms 范围                   │
# └─────────────────────────────────────────────────────────┘
SCROLL_WINDOW_PACKETS = 1   # 显示最近1包 = 100ms 的数据（严格贴合需求）
SCROLL_WINDOW_POINTS = SCROLL_WINDOW_PACKETS * POINTS_PER_CHANNEL  # 5000点

# ============================================================
# 通道配置（颜色、名称、波形类型）
# 扩展时只需在此列表中追加即可
# ============================================================
CHANNEL_CONFIG = [
    {
        "id": 0,
        "name": "通道 1 - 正弦波",
        "color": "#FF4444",
        "wave_type": "sine",
        "pen_width": 1,
    },
    {
        "id": 1,
        "name": "通道 2 - 余弦波",
        "color": "#4488FF",
        "wave_type": "cosine",
        "pen_width": 1,
    },
    {
        "id": 2,
        "name": "通道 3 - 三角波",
        "color": "#44CC44",
        "wave_type": "triangle",
        "pen_width": 1,
    },
    {
        "id": 3,
        "name": "通道 4 - 随机噪声",
        "color": "#FFCC00",
        "wave_type": "noise",
        "pen_width": 1,
    },
]

# ============================================================
# UI 主题配置
# ============================================================
THEME = {
    "bg_primary": "#1E1E2E",
    "bg_secondary": "#2A2A3C",
    "bg_plot": "#1A1A2A",
    "text_primary": "#E0E0E0",
    "text_secondary": "#A0A0B0",
    "border": "#3A3A4C",
    "grid_color": "#3A3A4C",
    "accent": "#5B8DEF",
    "success": "#44CC44",
    "danger": "#FF4444",
    "warning": "#FFCC00",
    "border_radius": "8px",
    "font_family": "'JetBrains Mono', 'Fira Code', 'Consolas', monospace",
    "font_size": "13px",
}

# ============================================================
# 波形生成参数
# ============================================================
WAVE_PARAMS = {
    "sine_freq": 5.0,        # 正弦波频率 Hz
    "cosine_freq": 3.0,      # 余弦波频率 Hz
    "triangle_freq": 2.0,    # 三角波频率 Hz
    "noise_amplitude": 1.5,  # 噪声幅值
    "amplitude": 3.0,        # 通用幅值
}

# Y轴范围（可手动调整，预留扩展接口）
Y_AXIS_RANGE = (-5.0, 5.0)
