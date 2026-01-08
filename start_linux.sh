#!/bin/bash

# ============================================
# LLM_RL 项目 Linux 原生启动脚本
# ============================================
# 用于 Ubuntu Linux 上的原生部署启动
# 不依赖 Docker，直接运行在系统上

set -e

# 颜色输出
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

# 日志函数
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

# 检查函数
check_requirements() {
    log_info "检查运行要求..."

    # 检查操作系统
    if [[ ! -f /etc/os-release ]]; then
        log_error "不支持的操作系统"
        exit 1
    fi

    source /etc/os-release
    if [[ "$ID" != "ubuntu" ]]; then
        log_error "此脚本仅支持 Ubuntu 系统"
        exit 1
    fi

    # 检查 Python
    if ! command -v python3 &> /dev/null; then
        log_error "Python3 未安装"
        exit 1
    fi

    # 检查虚拟环境
    VIRTUAL_ENV_PATH="${VIRTUAL_ENV_PATH:-~/llm_rl_env}"
    if [[ ! -d "$VIRTUAL_ENV_PATH" ]]; then
        log_error "虚拟环境不存在: $VIRTUAL_ENV_PATH"
        log_error "请先运行 ./deploy_ubuntu.sh 进行部署"
        exit 1
    fi

    # 检查环境配置文件
    if [[ ! -f .env ]]; then
        log_error ".env 配置文件不存在"
        log_error "请复制 env.example 到 .env 并配置"
        exit 1
    fi

    log_success "运行要求检查通过"
}

# 设置环境
setup_environment() {
    log_info "设置运行环境..."

    # 激活虚拟环境
    VIRTUAL_ENV_PATH="${VIRTUAL_ENV_PATH:-~/llm_rl_env}"
    source "$VIRTUAL_ENV_PATH/bin/activate"

    # 设置环境变量
    export FMIL_HOME="${FMIL_HOME:-/usr/local}"
    export LD_LIBRARY_PATH="$FMIL_HOME/lib:$LD_LIBRARY_PATH"
    export PKG_CONFIG_PATH="$FMIL_HOME/lib/pkgconfig:$PKG_CONFIG_PATH"

    # 加载 .env 文件
    if [[ -f .env ]]; then
        set -a
        source .env
        set +a
    fi

    # 设置默认值
    export STREAMLIT_SERVER_PORT="${STREAMLIT_SERVER_PORT:-8501}"
    export STREAMLIT_SERVER_ADDRESS="${STREAMLIT_SERVER_ADDRESS:-0.0.0.0}"
    export STREAMLIT_SERVER_HEADLESS="${STREAMLIT_SERVER_HEADLESS:-true}"
    export LOG_LEVEL="${LOG_LEVEL:-INFO}"
    export DEBUG="${DEBUG:-false}"

    # 设置 matplotlib 后端
    export MPLBACKEND=Agg

    # 设置 Python 路径
    export PYTHONPATH="$(pwd):$PYTHONPATH"

    log_success "环境设置完成"
}

# 检查依赖
check_dependencies() {
    log_info "检查 Python 依赖..."

    python3 -c "
import sys
import os

# 检查关键依赖
dependencies = [
    ('torch', 'PyTorch'),
    ('streamlit', 'Streamlit'),
    ('pyfmi', 'PyFMI'),
    ('gymnasium', 'Gymnasium'),
    ('pandas', 'Pandas'),
    ('numpy', 'NumPy'),
    ('matplotlib', 'Matplotlib'),
    ('plotly', 'Plotly'),
    ('openai', 'OpenAI'),
    ('python_dotenv', 'python-dotenv'),
    ('loguru', 'Loguru')
]

missing_deps = []
for module, name in dependencies:
    try:
        __import__(module.replace('_', ''))
        print(f'✅ {name} 已安装')
    except ImportError:
        missing_deps.append(name)
        print(f'❌ {name} 未安装')

if missing_deps:
    print(f'\\n❌ 缺少依赖: {', '.join(missing_deps)}')
    print('请运行: pip install -r requirements.txt')
    sys.exit(1)

print('\\n✅ 所有 Python 依赖检查通过')
"
}

# 测试 FMU
test_fmu() {
    log_info "测试 FMU 加载..."

    if [[ -f "LC_Frontier_5Cabinet_4_17_25.fmu" ]]; then
        python3 -c "
import os
import pyfmi as fmi

fmu_path = './LC_Frontier_5Cabinet_4_17_25.fmu'
try:
    model = fmi.load_fmu(fmu_path, kind='CS', log_level=0)
    print('✅ FMU 加载成功 - 将使用真实仿真模式')
    model.__del__()
except Exception as e:
    print(f'⚠️  FMU 加载失败: {str(e)}')
    print('将自动切换到模拟模式')
"
    else
        log_warn "FMU 文件不存在，将使用模拟模式"
    fi
}

# 创建日志目录
setup_logging() {
    mkdir -p logs

    # 设置日志文件
    LOG_FILE="${LOG_FILE:-./logs/app.log}"
    touch "$LOG_FILE"

    log_success "日志配置完成: $LOG_FILE"
}

# 检查端口
check_port() {
    local port="${STREAMLIT_SERVER_PORT:-8501}"

    if lsof -Pi :$port -sTCP:LISTEN -t >/dev/null; then
        log_error "端口 $port 已被占用"
        log_error "请更换端口或停止占用进程:"
        lsof -Pi :$port -sTCP:LISTEN
        exit 1
    fi

    log_success "端口 $port 可用"
}

# 启动应用
start_application() {
    local port="${STREAMLIT_SERVER_PORT:-8501}"
    local address="${STREAMLIT_SERVER_ADDRESS:-0.0.0.0}"

    log_info "启动 LLM_RL Dashboard..."
    log_info "====================================="
    log_info "访问地址: http://localhost:$port"
    log_info "停止应用: Ctrl+C"
    log_info "日志文件: ${LOG_FILE:-./logs/app.log}"
    log_info "====================================="

    # 启动 Streamlit 应用
    exec streamlit run demo_scripts/dashboard_app.py \
        --server.address="$address" \
        --server.port="$port" \
        --logger.level="${LOG_LEVEL:-INFO}" \
        2>&1 | tee -a "${LOG_FILE:-./logs/app.log}"
}

# 停止应用
stop_application() {
    local port="${STREAMLIT_SERVER_PORT:-8501}"

    log_info "停止应用..."

    # 查找并停止进程
    if lsof -ti :$port >/dev/null; then
        kill $(lsof -ti :$port)
        log_success "应用已停止"
    else
        log_warn "未找到运行中的应用"
    fi
}

# 显示帮助
show_help() {
    cat << EOF
LLM_RL Linux 启动脚本

用法:
  $0              # 启动应用
  $0 --stop       # 停止应用
  $0 --restart    # 重启应用
  $0 --status     # 查看状态
  $0 --check      # 检查环境
  $0 --help       # 显示帮助

选项:
  --stop          停止运行中的应用
  --restart       重启应用
  --status        显示应用运行状态
  --check         运行环境检查
  --help          显示此帮助信息

环境变量:
  VIRTUAL_ENV_PATH    虚拟环境路径 (默认: ~/llm_rl_env)
  STREAMLIT_SERVER_PORT    服务端口 (默认: 8501)
  LOG_FILE           日志文件路径 (默认: ./logs/app.log)

示例:
  # 启动应用
  $0

  # 指定端口启动
  STREAMLIT_SERVER_PORT=8502 $0

  # 后台运行
  nohup $0 > app.log 2>&1 &
EOF
}

# 检查状态
check_status() {
    local port="${STREAMLIT_SERVER_PORT:-8501}"

    echo "=== LLM_RL 应用状态 ==="
    echo "端口: $port"

    if lsof -Pi :$port -sTCP:LISTEN >/dev/null; then
        echo "状态: ✅ 运行中"
        echo "进程: $(lsof -Pi :$port -sTCP:LISTEN -t)"
        echo "访问: http://localhost:$port"
    else
        echo "状态: ❌ 未运行"
    fi

    # 检查虚拟环境
    VIRTUAL_ENV_PATH="${VIRTUAL_ENV_PATH:-~/llm_rl_env}"
    if [[ -d "$VIRTUAL_ENV_PATH" ]]; then
        echo "虚拟环境: ✅ 存在 ($VIRTUAL_ENV_PATH)"
    else
        echo "虚拟环境: ❌ 不存在"
    fi

    # 检查配置文件
    if [[ -f .env ]]; then
        echo "配置文件: ✅ 存在"
    else
        echo "配置文件: ❌ 不存在"
    fi

    # 检查日志
    LOG_FILE="${LOG_FILE:-./logs/app.log}"
    if [[ -f "$LOG_FILE" ]]; then
        echo "日志文件: ✅ 存在 ($LOG_FILE)"
        echo "日志大小: $(du -h "$LOG_FILE" | cut -f1)"
    else
        echo "日志文件: ❌ 不存在"
    fi
}

# 主函数
main() {
    case "${1:-}" in
        --help|-h)
            show_help
            exit 0
            ;;
        --stop)
            setup_environment
            stop_application
            exit 0
            ;;
        --restart)
            setup_environment
            stop_application
            sleep 2
            start_application
            ;;
        --status)
            setup_environment
            check_status
            exit 0
            ;;
        --check)
            check_requirements
            setup_environment
            check_dependencies
            test_fmu
            log_success "环境检查完成"
            exit 0
            ;;
        *)
            check_requirements
            setup_environment
            check_dependencies
            test_fmu
            setup_logging
            check_port
            start_application
            ;;
    esac
}

# 运行主函数
main "$@"
