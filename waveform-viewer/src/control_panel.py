"""
控制面板模块
提供模式选择、设备数量、启停按钮等控制组件。
与波形渲染逻辑解耦，仅通过信号通知主窗口。
"""

from PyQt6.QtCore import pyqtSignal, Qt, QRect
from PyQt6.QtGui import QPainter, QColor, QPolygon
from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QComboBox,
    QSpinBox,
    QPushButton,
    QGroupBox,
    QFrame,
    QStyleOptionComboBox,
    QStyle,
)

from src.config import THEME, CHANNEL_CONFIG


class StyledComboBox(QComboBox):
    """自定义 ComboBox，用 QPainter 绘制下拉箭头，避免 QSS border-trick 在 macOS 上渲染为方块"""

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # 箭头区域：右侧 30px
        arrow_x = self.width() - 24
        arrow_y = self.height() // 2 - 2
        size = 5

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(THEME["text_secondary"]))

        from PyQt6.QtCore import QPoint
        triangle = QPolygon([
            QPoint(arrow_x - size, arrow_y - 1),
            QPoint(arrow_x + size, arrow_y - 1),
            QPoint(arrow_x, arrow_y + size),
        ])
        painter.drawPolygon(triangle)
        painter.end()


class ControlPanel(QWidget):
    """
    控制面板组件。

    信号:
        start_requested(int): 请求启动，参数为模拟设备数量
        stop_requested(): 请求停止
    """

    start_requested = pyqtSignal(int)
    stop_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._is_running = False
        self._init_ui()
        self._apply_styles()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(16)

        # ---- 模式选择区 ----
        mode_group = QGroupBox("数据源配置")
        mode_layout = QVBoxLayout(mode_group)
        mode_layout.setSpacing(12)

        # 模式下拉（纵向排列，避免横向溢出）
        mode_label = QLabel("数据模式")
        self._mode_combo = StyledComboBox()
        self._mode_combo.addItem("Mock Mode（模拟数据）")
        self._mode_combo.setSizeAdjustPolicy(
            QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon
        )
        self._mode_combo.setMinimumContentsLength(12)
        mode_layout.addWidget(mode_label)
        mode_layout.addWidget(self._mode_combo)

        # 设备数量（纵向排列 + 自定义加减按钮替代原生箭头）
        device_label = QLabel("模拟设备数")
        mode_layout.addWidget(device_label)

        device_row = QHBoxLayout()
        device_row.setSpacing(8)

        self._device_minus_btn = QPushButton("−")
        self._device_minus_btn.setObjectName("spinBtn")
        self._device_minus_btn.setFixedSize(36, 36)
        self._device_minus_btn.clicked.connect(self._on_device_minus)

        self._device_spin = QSpinBox()
        self._device_spin.setRange(1, 50)
        self._device_spin.setValue(1)
        self._device_spin.setButtonSymbols(QSpinBox.ButtonSymbols.NoButtons)
        self._device_spin.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._device_spin.setFixedHeight(36)
        self._device_spin.setMinimumWidth(60)

        self._device_plus_btn = QPushButton("+")
        self._device_plus_btn.setObjectName("spinBtn")
        self._device_plus_btn.setFixedSize(36, 36)
        self._device_plus_btn.clicked.connect(self._on_device_plus)

        device_row.addWidget(self._device_minus_btn)
        device_row.addWidget(self._device_spin)
        device_row.addWidget(self._device_plus_btn)
        device_row.addStretch()
        mode_layout.addLayout(device_row)

        layout.addWidget(mode_group)

        # ---- 分隔线 ----
        separator = QFrame()
        separator.setFrameShape(QFrame.Shape.HLine)
        separator.setFrameShadow(QFrame.Shadow.Sunken)
        layout.addWidget(separator)

        # ---- 控制按钮区 ----
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(12)

        self._start_btn = QPushButton("▶  START")
        self._start_btn.setMinimumHeight(40)
        self._start_btn.setMinimumWidth(120)
        self._start_btn.setCursor(self._start_btn.cursor())
        self._start_btn.clicked.connect(self._on_start_clicked)

        self._stop_btn = QPushButton("■  STOP")
        self._stop_btn.setMinimumHeight(40)
        self._stop_btn.setMinimumWidth(120)
        self._stop_btn.setEnabled(False)
        self._stop_btn.clicked.connect(self._on_stop_clicked)

        btn_layout.addWidget(self._start_btn)
        btn_layout.addWidget(self._stop_btn)
        btn_layout.addStretch()
        layout.addLayout(btn_layout)

        layout.addStretch()

    def _apply_styles(self):
        self.setStyleSheet(f"""
            ControlPanel {{
                background-color: {THEME["bg_secondary"]};
                border-radius: {THEME["border_radius"]};
            }}
            QGroupBox {{
                color: {THEME["text_primary"]};
                font-family: {THEME["font_family"]};
                font-size: {THEME["font_size"]};
                font-weight: bold;
                border: 1px solid {THEME["border"]};
                border-radius: {THEME["border_radius"]};
                margin-top: 12px;
                padding: 20px 12px 12px 12px;
            }}
            QGroupBox::title {{
                subcontrol-origin: margin;
                left: 12px;
                padding: 0 6px;
            }}
            QLabel {{
                color: {THEME["text_secondary"]};
                font-family: {THEME["font_family"]};
                font-size: 12px;
                padding: 0;
                margin: 0;
            }}
            QComboBox {{
                background-color: {THEME["bg_primary"]};
                color: {THEME["text_primary"]};
                border: 1px solid {THEME["border"]};
                border-radius: 6px;
                padding: 8px 12px;
                font-family: {THEME["font_family"]};
                font-size: {THEME["font_size"]};
                min-height: 20px;
            }}
            QComboBox:hover {{
                border-color: {THEME["accent"]};
            }}
            QComboBox::drop-down {{
                subcontrol-origin: padding;
                subcontrol-position: center right;
                width: 30px;
                border: none;
            }}
            QComboBox::down-arrow {{
                image: none;
                width: 0;
                height: 0;
            }}
            QComboBox QAbstractItemView {{
                background-color: {THEME["bg_primary"]};
                color: {THEME["text_primary"]};
                selection-background-color: {THEME["accent"]};
                border: 1px solid {THEME["border"]};
                border-radius: 4px;
                padding: 4px;
            }}
            QSpinBox {{
                background-color: {THEME["bg_primary"]};
                color: {THEME["text_primary"]};
                border: 1px solid {THEME["border"]};
                border-radius: 6px;
                padding: 4px 8px;
                font-family: {THEME["font_family"]};
                font-size: 15px;
                font-weight: bold;
            }}
            QSpinBox:hover {{
                border-color: {THEME["accent"]};
            }}
            QPushButton#spinBtn {{
                background-color: {THEME["bg_primary"]};
                color: {THEME["text_primary"]};
                border: 1px solid {THEME["border"]};
                border-radius: 6px;
                font-size: 18px;
                font-weight: bold;
            }}
            QPushButton#spinBtn:hover {{
                background-color: {THEME["accent"]};
                color: #FFFFFF;
                border-color: {THEME["accent"]};
            }}
            QPushButton#spinBtn:pressed {{
                background-color: #4A7CD8;
            }}
            QPushButton#spinBtn:disabled {{
                background-color: #333344;
                color: #555566;
                border-color: #333344;
            }}
            QPushButton#startBtn {{
                background-color: {THEME["success"]};
                color: #FFFFFF;
                font-weight: bold;
                font-size: 14px;
                border: none;
                border-radius: 6px;
                padding: 8px 16px;
            }}
            QPushButton#startBtn:hover {{
                background-color: #3AB83A;
            }}
            QPushButton#startBtn:disabled {{
                background-color: #555555;
                color: #888888;
            }}
            QPushButton#stopBtn {{
                background-color: {THEME["danger"]};
                color: #FFFFFF;
                font-weight: bold;
                font-size: 14px;
                border: none;
                border-radius: 6px;
                padding: 8px 16px;
            }}
            QPushButton#stopBtn:hover {{
                background-color: #DD3333;
            }}
            QPushButton#stopBtn:disabled {{
                background-color: #555555;
                color: #888888;
            }}
            QFrame {{
                color: {THEME["border"]};
            }}
        """)
        self._start_btn.setObjectName("startBtn")
        self._stop_btn.setObjectName("stopBtn")

    def _on_start_clicked(self):
        device_count = self._device_spin.value()
        self._is_running = True
        self._start_btn.setEnabled(False)
        self._stop_btn.setEnabled(True)
        self._mode_combo.setEnabled(False)
        self._device_spin.setEnabled(False)
        self._device_minus_btn.setEnabled(False)
        self._device_plus_btn.setEnabled(False)
        self.start_requested.emit(device_count)

    def _on_stop_clicked(self):
        self._is_running = False
        self._start_btn.setEnabled(True)
        self._stop_btn.setEnabled(False)
        self._mode_combo.setEnabled(True)
        self._device_spin.setEnabled(True)
        self._device_minus_btn.setEnabled(True)
        self._device_plus_btn.setEnabled(True)
        self.stop_requested.emit()

    def _on_device_minus(self):
        self._device_spin.setValue(self._device_spin.value() - 1)

    def _on_device_plus(self):
        self._device_spin.setValue(self._device_spin.value() + 1)

    @property
    def is_running(self) -> bool:
        return self._is_running
