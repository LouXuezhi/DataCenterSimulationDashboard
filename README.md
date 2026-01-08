# LLM-RL: HPC实时仿真监控与智能分析平台

**LLM-RL** 是一个计算平台(HPC)实时仿真监控与智能分析平台，集成数字孪生、强化学习和大语言模型技术，为数据中心提供智能化的暖通系统控制和分析服务。

## 🎯 核心功能

1. **数字孪生仿真**：使用数字孪生技术对 Frontier HPC 的小型模型进行高保真物理仿真
2. **强化学习决策**：采用强化学习方法针对监控数据做出智能决策，保障HPC的暖通系统稳定运行
3. **LLM智能分析**：采用大语言模型对监控数据与决策过程进行实时分析并提供专家建议

## 📁 项目结构

```
├── frontier_env.py               # 基础环境接口
├── mh_frontier_env.py            # 多头环境接口
├── LC_Frontier_5Cabinet_4_17_25.fmu  # FMU仿真模型
├── MA_CA_PPO_preTrained/         # 预训练强化学习模型
├── MH_MA_CA_PPO_preTrained/      # 多头预训练模型
├── demo_scripts/                 # 演示脚本
├── Doc/                          # 详细文档
└── References/                   # 参考实现和服务器
```

## 🚀 快速开始

### Docker 部署（推荐）
```bash
./build.sh tsinghua --demo
# 访问 http://localhost:8501
```

### Linux 原生部署
```bash
./deploy_ubuntu.sh
./start_linux.sh
```

### Python 开发环境
```bash
pip install -r requirements.txt
export QWEN_API_KEY="your-api-key"
streamlit run demo_scripts/dashboard_app.py
```

## 📚 文档

详细文档请查看 [`Doc/`](Doc/) 目录：
- [快速入门](Doc/QUICK_START.md)
- [使用示例](Doc/USAGE_EXAMPLES.md)
- [API参考](Doc/API_REFERENCE.md)
- [部署指南](Doc/DEPLOYMENT_GUIDE.md)
- [故障排除](Doc/TROUBLESHOOTING.md)

## 🔧 系统要求

- **Python**: 3.8+
- **内存**: 8GB+ RAM (推荐 16GB+)
- **存储**: 10GB+ 可用空间
- **操作系统**: Linux/macOS/Windows (推荐 Ubuntu 20.04+)
- **Tips**: 非Linux系统需要重新编译fmu仿真文件, 对PyFMI也需要重新编译

**核心依赖**: PyTorch, Gymnasium, PyFMI, Streamlit, Qwen API
