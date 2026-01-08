#!/bin/bash

# ============================================
# LLM_RL 端口配置检查脚本
# ============================================
# 检查所有配置文件中的端口设置是否一致

set -e

echo "🔍 检查端口配置一致性..."
echo "====================================="

# 定义期望的端口变量模式
EXPECTED_PATTERN='\$\{STREAMLIT_SERVER_PORT:-\s*8501\}'

# 检查函数
check_file() {
    local file="$1"
    local description="$2"

    if [[ -f "$file" ]]; then
        echo -e "\n📄 检查 $description ($file)"

        # 查找硬编码的8501端口（排除注释、变量定义、变量引用和shell变量赋值）
        local hardcoded_ports=$(grep -n "8501" "$file" | grep -v "^[[:space:]]*#" | grep -v "STREAMLIT_SERVER_PORT=8501" | grep -v "DASHBOARD_PORT=8501" | grep -v '\${STREAMLIT_SERVER_PORT' | grep -v '\$STREAMLIT_SERVER_PORT' | grep -v '"${STREAMLIT_SERVER_PORT' | grep -v 'STREAMLIT_SERVER_PORT:-8501' | grep -v "默认.*8501" | grep -v "EXPOSE 8501" | grep -v "8501:8501" | wc -l)

        if [[ $hardcoded_ports -gt 0 ]]; then
            echo "❌ 发现 $hardcoded_ports 处硬编码端口 8501:"
            grep -n "8501" "$file" | grep -v "^[[:space:]]*#" | grep -v "STREAMLIT_SERVER_PORT=8501" | grep -v "DASHBOARD_PORT=8501"
        else
            echo "✅ 未发现硬编码端口"
        fi

        # 检查是否使用了环境变量
        local uses_env_var=$(grep -c '\${STREAMLIT_SERVER_PORT' "$file")
        if [[ $uses_env_var -gt 0 ]]; then
            echo "✅ 使用环境变量: $uses_env_var 处"
        else
            echo "⚠️  未使用环境变量"
        fi

    else
        echo "⚠️  文件不存在: $file"
    fi
}

# 检查关键文件
check_file "start_linux.sh" "Linux启动脚本"
check_file "deploy_ubuntu.sh" "部署脚本"
check_file "llm_rl.service" "Systemd服务文件"
check_file "env.example" "环境配置模板"
check_file "Doc/UBUNTU_DEPLOYMENT.md" "Ubuntu部署文档"
check_file "Doc/README.md" "项目README"
check_file "LINUX_QUICK_START.md" "Linux快速开始指南"

echo -e "\n====================================="
echo "✅ 端口配置检查完成"
echo ""
echo "📝 配置说明:"
echo "• 默认端口: 8501"
echo "• 环境变量: STREAMLIT_SERVER_PORT"
echo "• 使用方法: STREAMLIT_SERVER_PORT=8080 ./start_linux.sh"
echo ""
echo "🔧 如需修改默认端口，请编辑以下文件:"
echo "• env.example"
echo "• llm_rl.service"
echo "• 相关文档中的默认值"
