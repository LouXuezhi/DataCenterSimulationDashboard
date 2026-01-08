#!/bin/bash

# ============================================
# LLM_RL 项目 - Linux Ubuntu 部署脚本
# ============================================
# 此脚本在 Ubuntu 20.04/22.04/24.04 上测试通过
# 支持完整FMU仿真和模拟模式fallback

set -e  # 遇到错误立即退出

# 颜色输出
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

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

# 检查操作系统
check_os() {
    log_info "检查操作系统..."
    if [[ ! -f /etc/os-release ]]; then
        log_error "不支持的操作系统"
        exit 1
    fi

    source /etc/os-release
    if [[ "$ID" != "ubuntu" ]]; then
        log_error "此脚本仅支持 Ubuntu 系统"
        exit 1
    fi

    log_success "检测到 Ubuntu $VERSION_ID"
}

# 检查root权限
check_root() {
    if [[ $EUID -eq 0 ]]; then
        log_error "请不要使用root用户运行此脚本"
        exit 1
    fi
}

# 更新系统包
update_system() {
    log_info "更新系统包..."
    sudo apt-get update
    sudo apt-get upgrade -y
    log_success "系统包更新完成"
}

# 安装系统依赖
install_system_deps() {
    log_info "安装系统依赖..."

    # 基础编译工具
    sudo apt-get install -y \
        build-essential \
        cmake \
        swig \
        git \
        curl \
        wget \
        unzip \
        pkg-config

    # Python开发环境
    sudo apt-get install -y \
        python3 \
        python3-pip \
        python3-venv \
        python3-dev

    # 科学计算依赖
    sudo apt-get install -y \
        libgomp1 \
        libgfortran5 \
        liblapack3 \
        libblas3 \
        libatlas-base-dev

    # 图形界面支持 (如果需要GUI)
    # sudo apt-get install -y libgtk-3-dev libgirepository1.0-dev

    log_success "系统依赖安装完成"
}

# 创建Python虚拟环境
setup_python_env() {
    log_info "创建Python虚拟环境..."

    # 创建虚拟环境
    python3 -m venv ~/llm_rl_env

    # 激活虚拟环境
    source ~/llm_rl_env/bin/activate

    # 升级pip
    pip install --upgrade pip setuptools wheel

    log_success "Python虚拟环境创建完成"
}

# 安装FMI Library (FMIL)
install_fmil() {
    log_info "安装FMI Library (FMIL)..."

    # 激活虚拟环境
    source ~/llm_rl_env/bin/activate

    # 创建临时目录
    TEMP_DIR=$(mktemp -d)
    cd "$TEMP_DIR"

    # 下载并编译FMIL
    log_info "下载FMIL源码..."
    git clone https://github.com/modelon-community/fmi-library.git
    cd fmi-library

    # 清理可能的旧构建
    rm -rf build
    mkdir build
    cd build

    # 配置并编译
    log_info "编译FMIL..."
    cmake .. -DFMILIB_INSTALL_PREFIX=/usr/local
    make -j$(nproc)
    sudo make install

    # 更新库缓存
    sudo ldconfig

    # 清理临时文件
    cd /
    rm -rf "$TEMP_DIR"

    # 设置环境变量
    export FMIL_HOME=/usr/local
    export LD_LIBRARY_PATH=/usr/local/lib:$LD_LIBRARY_PATH
    export PKG_CONFIG_PATH=/usr/local/lib/pkgconfig:$PKG_CONFIG_PATH

    # 保存到bashrc
    echo 'export FMIL_HOME=/usr/local' >> ~/.bashrc
    echo 'export LD_LIBRARY_PATH=/usr/local/lib:$LD_LIBRARY_PATH' >> ~/.bashrc
    echo 'export PKG_CONFIG_PATH=/usr/local/lib/pkgconfig:$PKG_CONFIG_PATH' >> ~/.bashrc

    log_success "FMIL安装完成"
}

# 安装Python依赖
install_python_deps() {
    log_info "安装Python依赖..."

    # 激活虚拟环境
    source ~/llm_rl_env/bin/activate

    # 安装numpy (PyFMI依赖)
    log_info "安装NumPy..."
    pip install numpy

    # 安装Cython (PyFMI编译依赖)
    log_info "安装Cython..."
    pip install Cython==0.29.36

    # 安装PyFMI
    log_info "安装PyFMI..."
    pip install pyfmi

    # 验证PyFMI安装
    python3 -c "import pyfmi; print('PyFMI版本:', pyfmi.__version__)"

    # 安装核心依赖
    log_info "安装核心Python依赖..."
    pip install \
        torch \
        gymnasium \
        scipy \
        pandas \
        matplotlib \
        plotly \
        streamlit \
        openai \
        python-dotenv \
        loguru \
        requests

    log_success "Python依赖安装完成"
}

# 配置项目
setup_project() {
    log_info "配置项目..."

    # 获取项目目录 (假设脚本在项目根目录)
    PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

    cd "$PROJECT_DIR"

    # 设置文件权限
    chmod 644 *.fmu *.csv 2>/dev/null || true
    chmod +x *.sh *.py 2>/dev/null || true

    # 创建日志目录
    mkdir -p logs

    # 创建环境配置文件
    if [[ ! -f .env ]]; then
        log_warn "创建环境配置文件模板 (.env)"
        cat > .env << 'EOF'
# LLM API 配置
QWEN_API_KEY=your-qwen-api-key-here
QWEN_BASE_URL=https://dashscope.aliyuncs.com/api/v1/services/aigc/text-generation/generation
QWEN_MODEL=qwen-turbo

# 应用配置
STREAMLIT_SERVER_PORT=8501
STREAMLIT_SERVER_HEADLESS=true
STREAMLIT_SERVER_ADDRESS=0.0.0.0

# 调试模式
DEBUG=false
LOG_LEVEL=INFO

# FMU配置 (可选)
FMU_PATH=./LC_Frontier_5Cabinet_4_17_25.fmu
USE_SIMULATION_MODE=false
EOF
        log_info "请编辑 .env 文件配置API密钥和其他设置"
    fi

    log_success "项目配置完成"
}

# 验证安装
verify_installation() {
    log_info "验证安装..."

    # 激活虚拟环境
    source ~/llm_rl_env/bin/activate

    # 检查Python版本
    python3 --version

    # 检查关键包
    python3 -c "
import sys
print('Python版本:', sys.version)

try:
    import torch
    print('PyTorch版本:', torch.__version__)
except ImportError as e:
    print('PyTorch导入失败:', e)

try:
    import pyfmi
    print('PyFMI版本:', pyfmi.__version__)
except ImportError as e:
    print('PyFMI导入失败:', e)

try:
    import gymnasium as gym
    print('Gymnasium版本:', gym.__version__)
except ImportError as e:
    print('Gymnasium导入失败:', e)

try:
    import streamlit
    print('Streamlit版本:', streamlit.__version__)
except ImportError as e:
    print('Streamlit导入失败:', e)
"

    # 测试FMU加载 (如果存在)
    if [[ -f "LC_Frontier_5Cabinet_4_17_25.fmu" ]]; then
        log_info "测试FMU加载..."
        python3 -c "
import os
import pyfmi as fmi

fmu_path = './LC_Frontier_5Cabinet_4_17_25.fmu'
try:
    model = fmi.load_fmu(fmu_path, kind='CS', log_level=0)
    print('✅ FMU加载成功')
except Exception as e:
    print('⚠️  FMU加载失败 (将使用模拟模式):', str(e))
"
    else
        log_warn "未找到FMU文件，将使用模拟模式"
    fi

    log_success "安装验证完成"
}

# 创建启动脚本
create_launch_script() {
    log_info "创建启动脚本..."

    cat > launch.sh << 'EOF'
#!/bin/bash

# LLM_RL 项目启动脚本

# 激活虚拟环境
source ~/llm_rl_env/bin/activate

# 设置环境变量
export FMIL_HOME=/usr/local
export LD_LIBRARY_PATH=/usr/local/lib:$LD_LIBRARY_PATH
export PKG_CONFIG_PATH=/usr/local/lib/pkgconfig:$PKG_CONFIG_PATH

# 加载环境配置文件
if [[ -f .env ]]; then
    set -a
    source .env
    set +a
fi

# 启动应用
echo "启动 LLM_RL Dashboard..."
echo "访问地址: http://localhost:${STREAMLIT_SERVER_PORT:-8501}"
echo "按 Ctrl+C 停止应用"
echo ""

streamlit run demo_scripts/dashboard_app.py \
    --server.address=${STREAMLIT_SERVER_ADDRESS:-0.0.0.0} \
    --server.port=${STREAMLIT_SERVER_PORT:-8501}
EOF

    chmod +x launch.sh
    log_success "启动脚本创建完成"
}

# 主函数
main() {
    log_info "开始部署 LLM_RL 项目到 Ubuntu..."
    log_info "====================================="

    check_os
    check_root

    update_system
    install_system_deps
    setup_python_env
    install_fmil
    install_python_deps
    setup_project
    create_launch_script
    verify_installation

    log_success "====================================="
    log_success "部署完成！"
    log_success ""
    log_success "使用方法:"
    log_success "1. 编辑 .env 文件配置API密钥"
    log_success "2. 运行 ./launch.sh 启动应用"
    log_success "3. 访问 http://localhost:\${STREAMLIT_SERVER_PORT:-8501}"
    log_success ""
    log_success "虚拟环境: ~/llm_rl_env"
    log_success "项目目录: $(pwd)"
}

# 参数处理
case "${1:-}" in
    --help|-h)
        echo "LLM_RL Ubuntu 部署脚本"
        echo ""
        echo "用法:"
        echo "  $0              # 完整部署"
        echo "  $0 --help       # 显示帮助"
        echo "  $0 --verify     # 仅验证安装"
        echo "  $0 --launch     # 启动应用"
        echo ""
        exit 0
        ;;
    --verify)
        verify_installation
        exit 0
        ;;
    --launch)
        if [[ -f launch.sh ]]; then
            ./launch.sh
        else
            log_error "启动脚本不存在，请先运行完整部署"
            exit 1
        fi
        ;;
    *)
        main
        ;;
esac
