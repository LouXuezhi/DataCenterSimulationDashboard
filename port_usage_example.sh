#!/bin/bash

# ============================================
# LLM_RL 端口使用示例
# ============================================
# 演示如何使用自定义端口启动应用

echo "🚀 LLM_RL 端口配置使用示例"
echo "====================================="
echo ""

# 示例1：使用默认端口 8501
echo "📝 示例1：使用默认端口 8501"
echo "命令: ./start_linux.sh"
echo "访问: http://localhost:8501"
echo ""

# 示例2：使用自定义端口
echo "📝 示例2：使用自定义端口 8080"
echo "命令: STREAMLIT_SERVER_PORT=8080 ./start_linux.sh"
echo "访问: http://localhost:8080"
echo ""

# 示例3：设置环境变量后启动
echo "📝 示例3：设置环境变量后启动"
echo "export STREAMLIT_SERVER_PORT=9000"
echo "./start_linux.sh"
echo "访问: http://localhost:9000"
echo ""

# 示例4：修改 .env 文件
echo "📝 示例4：修改 .env 文件设置端口"
echo "# 编辑 .env 文件:"
echo "STREAMLIT_SERVER_PORT=7000"
echo ""
echo "# 然后启动:"
echo "./start_linux.sh"
echo "访问: http://localhost:7000"
echo ""

# 示例5：检查当前端口配置
echo "📝 示例5：检查端口配置"
echo "命令: ./check_port_config.sh"
echo ""

echo "💡 提示:"
echo "• 默认端口: 8501"
echo "• 环境变量优先级: 环境变量 > .env文件 > 默认值"
echo "• 端口范围: 建议使用 1024-65535 范围内的未占用端口"
echo "• 检查端口占用: lsof -i :端口号 或 netstat -tlnp | grep 端口号"
echo ""

echo "🔍 当前环境变量:"
echo "STREAMLIT_SERVER_PORT: ${STREAMLIT_SERVER_PORT:-未设置(使用默认8501)}"
