# 多通道波形可视化系统 - 项目设计文档

## 1. 系统架构

```mermaid
flowchart TD
    A[MainWindow 主窗口] --> B[ControlPanel 控制面板]
    A --> C[PlotWidget 波形渲染]
    A --> D[StatusBar 状态栏]
    B --> E[MockDataGenerator 模拟数据源]
    E -->|Signal: data_ready| C
    C --> F[4通道波形渲染 pyqtgraph]
    
    subgraph 数据流
        E -->|QThread| G[生成交错数组]
        G -->|Signal 跨线程| H[split_interleaved_array]
        H --> I[update_waveform 批量setData]
    end
```

## 2. 模块设计

```
waveform-viewer/
├── src/
│   ├── __init__.py
│   ├── main.py                 # 入口
│   ├── main_window.py          # 主窗口布局与控制逻辑
│   ├── plot_widget.py          # 波形渲染核心（PlotWidget类）
│   ├── data_generator.py       # Mock数据生成器（QThread）
│   ├── control_panel.py        # 控制面板（模式选择、启停按钮）
│   └── config.py               # 全局配置（颜色、采样率等）
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── README.md
├── .gitignore
└── docs/
    └── project_design.md
```

## 3. 核心数据流

- 采样率：50kHz（每通道）
- 数据包频率：10Hz（每100ms一包）
- 每包每通道点数：50000 / 10 = 5000 点
- 交错数组长度：5000 × 4 = 20000 点
- 4通道波形：v1正弦波、v2余弦波、v3三角波、v4随机噪声

## 4. 通道配色方案

| 通道 | 波形类型 | 颜色 | HEX |
|------|---------|------|-----|
| v1   | 正弦波   | 红色 | #FF4444 |
| v2   | 余弦波   | 蓝色 | #4488FF |
| v3   | 三角波   | 绿色 | #44CC44 |
| v4   | 随机噪声 | 黄色 | #FFCC00 |

## 5. UI/UX 规范

- 背景色：深色主题 `#1E1E2E`
- 面板背景：`#2A2A3C`
- 卡片圆角：8px
- 间距：8px / 16px / 24px
- 字体：等宽字体，主字号 13px
- 网格线：浅色虚线 `#3A3A4C`
