#!/bin/bash
# 多通道波形可视化系统 - 一键启动脚本

set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_DIR="$SCRIPT_DIR/waveform-viewer"
VENV_DIR="$PROJECT_DIR/venv"

echo "========================================="
echo "  多通道波形可视化系统 - 启动中..."
echo "========================================="

# 检查 Python
if command -v python3 &>/dev/null; then
    PYTHON=python3
elif command -v python &>/dev/null; then
    PYTHON=python
else
    echo "❌ 未找到 Python，请先安装 Python 3.10+"
    exit 1
fi

echo "🐍 Python: $($PYTHON --version)"

# 创建虚拟环境（首次运行）
if [ ! -d "$VENV_DIR" ]; then
    echo "📦 首次运行，创建虚拟环境..."
    $PYTHON -m venv "$VENV_DIR"
fi

# 激活虚拟环境
source "$VENV_DIR/bin/activate"

# 安装依赖（首次或依赖变更时）
MARKER="$VENV_DIR/.deps_installed"
REQ_FILE="$PROJECT_DIR/requirements.txt"

if [ ! -f "$MARKER" ] || [ "$REQ_FILE" -nt "$MARKER" ]; then
    echo "📥 安装依赖..."
    pip install -q -r "$REQ_FILE"
    touch "$MARKER"
else
    echo "✅ 依赖已就绪"
fi

# 启动应用
echo "🚀 启动波形可视化系统"
echo "========================================="
cd "$PROJECT_DIR"
$PYTHON -m src.main
