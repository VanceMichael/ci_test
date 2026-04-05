# 多通道波形可视化系统 Dockerfile
# 支持 ARM64 和 AMD64 跨平台构建
# 使用 Poetry 管理依赖

FROM python:3.11-slim AS base

# 安装系统依赖（PyQt6 需要的图形库）
RUN apt-get update && apt-get install -y --no-install-recommends \
    libgl1-mesa-glx \
    libegl1 \
    libxkbcommon0 \
    libdbus-1-3 \
    libfontconfig1 \
    libx11-xcb1 \
    libxcb-icccm4 \
    libxcb-image0 \
    libxcb-keysyms1 \
    libxcb-randr0 \
    libxcb-render-util0 \
    libxcb-shape0 \
    libxcb-xfixes0 \
    libxcb-xinerama0 \
    libxcb-cursor0 \
    curl \
    && rm -rf /var/lib/apt/lists/*

# 安装 Poetry
RUN curl -sSL https://install.python-poetry.org | python3 -
ENV PATH="/root/.local/bin:${PATH}"

# 配置 Poetry：不创建虚拟环境，直接安装到系统 Python
RUN poetry config virtualenvs.create false

WORKDIR /app

# 复制依赖文件
COPY pyproject.toml ./

# 安装运行时依赖（不包含开发依赖）
RUN poetry install --no-root --without dev

# 复制源代码
COPY src/ ./src/

# PyQt GUI 应用需要 DISPLAY 环境变量
ENV QT_QPA_PLATFORM=offscreen
ENV PYTHONUNBUFFERED=1

CMD ["python", "-m", "src.main"]
