"""
主窗口模块
负责整体布局编排、组件组装、信号连接。
不包含波形渲染或数据生成的具体逻辑。
"""

import logging
from datetime import datetime

from PyQt6.QtCore import QTimer, Qt
from PyQt6.QtWidgets import (
    QMainWindow,
    QWidget,
    QHBoxLayout,
    QVBoxLayout,
    QLabel,
    QFrame,
)

from src.config import THEME, SAMPLE_RATE
from src.control_panel import ControlPanel
from src.plot_widget import PlotWidget
from src.data_generator import DataGenerator

logger = logging.getLogger(__name__)


class MainWindow(QMainWindow):
    """应用主窗口"""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("多通道波形可视化系统")
        self.setMinimumSize(1200, 700)
        self.resize(1400, 800)

        self._generator = None
        self._start_time = None
        self._elapsed_timer = QTimer(self)
        self._elapsed_timer.setInterval(1000)  # 每秒更新运行时长
        self._elapsed_timer.timeout.connect(self._update_elapsed_time)

        self._init_ui()
        self._connect_signals()
        self._apply_global_styles()

        logger.info("主窗口初始化完成")

    def _init_ui(self):
        central = QWidget()
        self.setCentralWidget(central)

        main_layout = QHBoxLayout(central)
        main_layout.setContentsMargins(16, 16, 16, 16)
        main_layout.setSpacing(16)

        # ---- 左侧：控制面板 ----
        self._control_panel = ControlPanel()
        self._control_panel.setFixedWidth(320)
        main_layout.addWidget(self._control_panel)

        # ---- 右侧：波形区 + 状态栏 ----
        right_layout = QVBoxLayout()
        right_layout.setSpacing(12)

        # 波形渲染区（卡片容器）
        plot_card = QFrame()
        plot_card.setObjectName("plotCard")
        plot_card_layout = QVBoxLayout(plot_card)
        plot_card_layout.setContentsMargins(8, 8, 8, 8)

        self._plot_widget = PlotWidget()
        plot_card_layout.addWidget(self._plot_widget)
        right_layout.addWidget(plot_card, stretch=1)

        # ---- 状态栏 ----
        status_card = QFrame()
        status_card.setObjectName("statusCard")
        status_layout = QHBoxLayout(status_card)
        status_layout.setContentsMargins(16, 8, 16, 8)
        status_layout.setSpacing(24)

        self._status_label = QLabel("状态：就绪")
        self._sample_rate_label = QLabel(f"采样率：{SAMPLE_RATE // 1000}kHz")
        self._device_count_label = QLabel("模拟设备数：0")
        self._elapsed_label = QLabel("运行时长：00:00:00")

        for lbl in [
            self._status_label,
            self._sample_rate_label,
            self._device_count_label,
            self._elapsed_label,
        ]:
            lbl.setObjectName("statusLabel")
            status_layout.addWidget(lbl)

        status_layout.addStretch()
        right_layout.addWidget(status_card)

        main_layout.addLayout(right_layout, stretch=1)

    def _connect_signals(self):
        self._control_panel.start_requested.connect(self._on_start)
        self._control_panel.stop_requested.connect(self._on_stop)

    def _on_start(self, device_count: int):
        """启动数据采集"""
        logger.info("启动数据采集，模拟设备数: %d", device_count)

        # 重置波形
        self._plot_widget.reset_waveform()

        # 创建并启动数据生成器
        self._generator = DataGenerator(device_count=device_count)
        # 信号槽连接：数据生成器 -> 波形控件（跨线程安全）
        self._generator.data_ready.connect(
            self._plot_widget.on_data_received,
            Qt.ConnectionType.QueuedConnection,
        )
        self._generator.start()

        # 更新状态
        self._status_label.setText("状态：运行中")
        self._status_label.setStyleSheet(f"color: {THEME['success']};")
        self._device_count_label.setText(f"模拟设备数：{device_count}")

        # 启动计时
        self._start_time = datetime.now()
        self._elapsed_timer.start()

    def _on_stop(self):
        """停止数据采集"""
        logger.info("停止数据采集")

        if self._generator:
            self._generator.stop()
            self._generator.data_ready.disconnect()
            self._generator = None

        self._elapsed_timer.stop()

        # 更新状态
        self._status_label.setText("状态：已停止")
        self._status_label.setStyleSheet(f"color: {THEME['warning']};")

    def _update_elapsed_time(self):
        """更新运行时长显示"""
        if self._start_time:
            elapsed = datetime.now() - self._start_time
            total_seconds = int(elapsed.total_seconds())
            hours = total_seconds // 3600
            minutes = (total_seconds % 3600) // 60
            seconds = total_seconds % 60
            self._elapsed_label.setText(
                f"运行时长：{hours:02d}:{minutes:02d}:{seconds:02d}"
            )

    def _apply_global_styles(self):
        self.setStyleSheet(f"""
            QMainWindow {{
                background-color: {THEME["bg_primary"]};
            }}
            QWidget {{
                background-color: {THEME["bg_primary"]};
                color: {THEME["text_primary"]};
                font-family: {THEME["font_family"]};
                font-size: {THEME["font_size"]};
            }}
            #plotCard {{
                background-color: {THEME["bg_secondary"]};
                border: 1px solid {THEME["border"]};
                border-radius: {THEME["border_radius"]};
            }}
            #statusCard {{
                background-color: {THEME["bg_secondary"]};
                border: 1px solid {THEME["border"]};
                border-radius: {THEME["border_radius"]};
                min-height: 40px;
            }}
            #statusLabel {{
                color: {THEME["text_secondary"]};
                font-size: 12px;
            }}
        """)

    def closeEvent(self, event):
        """窗口关闭时安全停止线程"""
        if self._generator:
            logger.info("窗口关闭，停止数据生成器")
            self._generator.stop()
        event.accept()
