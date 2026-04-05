#!/bin/bash
# 压力测试一键运行脚本
# 用法: ./tests/run_stress_test.sh [设备数] [时长秒]

set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
VENV_DIR="$PROJECT_DIR/venv"
DEVICES=${1:-10}
DURATION=${2:-300}

echo "========================================="
echo "  压力测试 - 设备数: $DEVICES / 时长: ${DURATION}s"
echo "========================================="

# 确保虚拟环境存在
if [ ! -d "$VENV_DIR" ]; then
    echo "📦 创建虚拟环境..."
    python3 -m venv "$VENV_DIR"
fi

source "$VENV_DIR/bin/activate"

# 安装依赖（含 psutil）
pip install -q -r "$PROJECT_DIR/requirements.txt"

cd "$PROJECT_DIR"
python -m tests.stress_test --devices "$DEVICES" --duration "$DURATION"

echo ""
echo "📄 报告文件: tests/stress_test_report.txt"
