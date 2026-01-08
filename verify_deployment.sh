#!/bin/bash

# ============================================
# LLM_RL Linux 部署验证脚本
# ============================================
# 验证完整的 Linux Ubuntu 部署是否成功

set -e

# 颜色输出
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

# 计数器
PASSED=0
FAILED=0
WARNINGS=0

# 日志函数
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
    ((WARNINGS++))
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
    ((FAILED++))
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
    ((PASSED++))
}

# 检查操作系统
check_os() {
    log_info "检查操作系统..."
    if [[ ! -f /etc/os-release ]]; then
        log_error "无法检测操作系统"
        return 1
    fi

    source /etc/os-release
    if [[ "$ID" == "ubuntu" ]]; then
        log_success "Ubuntu $VERSION_ID 检测成功"
        return 0
    else
        log_error "不支持的操作系统: $PRETTY_NAME"
        return 1
    fi
}

# 检查文件权限
check_permissions() {
    log_info "检查文件权限..."

    local issues=0

    # 检查脚本可执行权限
    for script in deploy_ubuntu.sh start_linux.sh check_environment.py; do
        if [[ -f "$script" && -x "$script" ]]; then
            log_success "$script 权限正确"
        else
            log_error "$script 权限不正确或文件不存在"
            issues=$((issues + 1))
        fi
    done

    # 检查 FMU 文件权限
    if [[ -f "LC_Frontier_5Cabinet_4_17_25.fmu" ]]; then
        if [[ $(stat -c %a "LC_Frontier_5Cabinet_4_17_25.fmu") == "644" ]]; then
            log_success "FMU 文件权限正确"
        else
            log_warn "FMU 文件权限建议为 644"
        fi
    else
        log_warn "FMU 文件不存在，将使用模拟模式"
    fi

    return $issues
}

# 检查配置文件
check_config() {
    log_info "检查配置文件..."

    local issues=0

    # 检查 .env 文件
    if [[ -f ".env" ]]; then
        log_success ".env 文件存在"

        # 检查关键配置
        if grep -q "QWEN_API_KEY=your-" .env 2>/dev/null; then
            log_warn "QWEN_API_KEY 仍为默认值，请配置真实API密钥"
        elif grep -q "^QWEN_API_KEY=" .env; then
            log_success "QWEN_API_KEY 已配置"
        else
            log_error ".env 文件中缺少 QWEN_API_KEY 配置"
            issues=$((issues + 1))
        fi
    else
        log_error ".env 文件不存在，请复制 env.example 到 .env 并配置"
        issues=$((issues + 1))
    fi

    # 检查 requirements 文件
    if [[ -f "requirements-linux.txt" ]]; then
        log_success "requirements-linux.txt 存在"
    else
        log_error "requirements-linux.txt 文件不存在"
        issues=$((issues + 1))
    fi

    return $issues
}

# 检查虚拟环境
check_virtualenv() {
    log_info "检查 Python 虚拟环境..."

    local venv_path="${VIRTUAL_ENV_PATH:-~/llm_rl_env}"

    if [[ -d "$venv_path" ]]; then
        log_success "虚拟环境存在: $venv_path"

        # 检查激活脚本
        if [[ -f "$venv_path/bin/activate" ]]; then
            log_success "虚拟环境激活脚本存在"
        else
            log_error "虚拟环境激活脚本不存在"
            return 1
        fi

        # 激活并检查 Python
        source "$venv_path/bin/activate"
        if python3 --version >/dev/null 2>&1; then
            log_success "虚拟环境 Python 可用"
        else
            log_error "虚拟环境 Python 不可用"
            return 1
        fi
    else
        log_error "虚拟环境不存在: $venv_path"
        log_error "请先运行 ./deploy_ubuntu.sh 进行部署"
        return 1
    fi

    return 0
}

# 检查系统依赖
check_system_deps() {
    log_info "检查系统依赖..."

    local issues=0

    # 检查关键命令
    local commands=("python3" "pip3" "cmake" "gcc" "swig" "ldconfig")
    for cmd in "${commands[@]}"; do
        if command -v "$cmd" >/dev/null 2>&1; then
            log_success "$cmd 已安装"
        else
            log_error "$cmd 未安装"
            issues=$((issues + 1))
        fi
    done

    # 检查 FMIL
    if ldconfig -p | grep -q fmil; then
        log_success "FMIL 库已注册"
    else
        log_warn "FMIL 库未找到，将影响 FMU 功能"
    fi

    return $issues
}

# 检查 Python 包
check_python_packages() {
    log_info "检查 Python 包..."

    local issues=0

    # 激活虚拟环境
    local venv_path="${VIRTUAL_ENV_PATH:-~/llm_rl_env}"
    source "$venv_path/bin/activate"

    # 检查关键包
    local packages=(
        "torch:PyTorch"
        "pyfmi:PyFMI"
        "gymnasium:Gymnasium"
        "streamlit:Streamlit"
        "pandas:Pandas"
        "numpy:NumPy"
        "matplotlib:Matplotlib"
        "plotly:Plotly"
        "openai:OpenAI"
        "python_dotenv:python-dotenv"
        "loguru:Loguru"
    )

    for package_info in "${packages[@]}"; do
        IFS=':' read -r package name <<< "$package_info"
        if python3 -c "import $package" >/dev/null 2>&1; then
            log_success "$name 已安装"
        else
            log_error "$name 未安装"
            issues=$((issues + 1))
        fi
    done

    return $issues
}

# 测试 FMU 功能
test_fmu() {
    log_info "测试 FMU 功能..."

    # 激活虚拟环境
    local venv_path="${VIRTUAL_ENV_PATH:-~/llm_rl_env}"
    source "$venv_path/bin/activate"

    # 设置环境变量
    export FMIL_HOME=/usr/local
    export LD_LIBRARY_PATH=/usr/local/lib:$LD_LIBRARY_PATH

    # 测试脚本
    python3 -c "
import sys
import os

print('测试 FMU 加载...')
try:
    import pyfmi as fmi

    fmu_path = './LC_Frontier_5Cabinet_4_17_25.fmu'
    if os.path.exists(fmu_path):
        try:
            model = fmi.load_fmu(fmu_path, kind='CS', log_level=0)
            print('✅ FMU 加载成功')
            model.__del__()  # 清理
            sys.exit(0)
        except Exception as e:
            print(f'⚠️  FMU 加载失败: {str(e)}')
            sys.exit(1)
    else:
        print('⚠️  FMU 文件不存在，将使用模拟模式')
        sys.exit(0)

except ImportError as e:
    print(f'❌ PyFMI 导入失败: {str(e)}')
    sys.exit(1)
"

    local result=$?
    if [[ $result -eq 0 ]]; then
        log_success "FMU 功能测试通过"
    else
        log_warn "FMU 功能测试失败，将使用模拟模式"
    fi

    return $result
}

# 检查网络连接
check_network() {
    log_info "检查网络连接..."

    local issues=0

    # 测试基本连接
    if ping -c 1 -W 2 8.8.8.8 >/dev/null 2>&1; then
        log_success "网络连接正常"
    else
        log_error "网络连接失败"
        issues=$((issues + 1))
    fi

    # 测试 PyPI
    if curl -I --connect-timeout 5 https://pypi.org/ >/dev/null 2>&1; then
        log_success "PyPI 连接正常"
    else
        log_warn "PyPI 连接受限，可能需要配置代理"
    fi

    # 测试 Qwen API
    if curl -I --connect-timeout 5 https://dashscope.aliyuncs.com/ >/dev/null 2>&1; then
        log_success "Qwen API 连接正常"
    else
        log_warn "Qwen API 连接受限，请检查网络或代理设置"
    fi

    return $issues
}

# 检查日志和目录
check_directories() {
    log_info "检查目录和文件..."

    local issues=0

    # 检查日志目录
    if [[ -d "logs" ]]; then
        log_success "日志目录存在"
    else
        log_warn "日志目录不存在，将自动创建"
        mkdir -p logs
    fi

    # 检查数据文件
    if [[ -f "input_04-07-24.csv" ]]; then
        log_success "数据文件存在"
    else
        log_error "数据文件不存在: input_04-07-24.csv"
        issues=$((issues + 1))
    fi

    # 检查关键脚本
    local scripts=("frontier_env.py" "demo_scripts/dashboard_app.py")
    for script in "${scripts[@]}"; do
        if [[ -f "$script" ]]; then
            log_success "$script 存在"
        else
            log_error "$script 不存在"
            issues=$((issues + 1))
        fi
    done

    return $issues
}

# 生成报告
generate_report() {
    echo
    echo "========================================"
    echo "📊 部署验证报告"
    echo "========================================"

    echo "✅ 通过检查: $PASSED"
    echo "⚠️  警告: $WARNINGS"
    echo "❌ 失败: $FAILED"

    local total=$((PASSED + WARNINGS + FAILED))

    if [[ $FAILED -eq 0 ]]; then
        if [[ $WARNINGS -eq 0 ]]; then
            echo
            echo "🎉 所有检查通过！部署成功。"
            echo "运行以下命令启动应用："
            echo "  ./start_linux.sh"
            return 0
        else
            echo
            echo "👍 部署基本成功，但有一些警告。"
            echo "建议处理警告信息以获得最佳体验。"
            return 0
        fi
    else
        echo
        echo "❌ 发现 $FAILED 个关键问题需要解决。"
        echo "请根据上述错误信息修复问题后重新运行验证。"
        return 1
    fi
}

# 主函数
main() {
    log_info "开始 LLM_RL Linux 部署验证..."
    log_info "====================================="

    local start_time=$(date +%s)

    # 运行所有检查
    check_os
    check_permissions
    check_config
    check_virtualenv
    check_system_deps
    check_python_packages
    test_fmu
    check_network
    check_directories

    local end_time=$(date +%s)
    local duration=$((end_time - start_time))

    log_info "验证完成，耗时 ${duration} 秒"

    generate_report
}

# 参数处理
case "${1:-}" in
    --help|-h)
        echo "LLM_RL Linux 部署验证脚本"
        echo ""
        echo "用法:"
        echo "  $0              # 运行完整验证"
        echo "  $0 --help       # 显示帮助"
        echo ""
        exit 0
        ;;
    *)
        main
        ;;
esac
