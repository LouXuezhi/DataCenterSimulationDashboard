#!/bin/bash

# LLM_RL 项目启动脚本

# 激活虚拟环境
source /home/llmrl/llm_rl_env/bin/activate

# 设置环境变量
export FMIL_HOME=/usr/local
export LD_LIBRARY_PATH=/usr/local/lib:$LD_LIBRARY_PATH
export PKG_CONFIG_PATH=/usr/local/lib/pkgconfig:$PKG_CONFIG_PATH

# 设置Python路径以访问conda中的PyFMI
export PYTHONPATH=/home/llmrl/miniconda3/envs/pyfmi_env/lib/python3.10/site-packages:$PYTHONPATH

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
