# 🚀 Linux Ubuntu 快速部署指南

## 📋 前置要求

- **操作系统**: Ubuntu 20.04 LTS 或更新版本
- **权限**: sudo 权限（用于安装系统包）
- **网络**: 稳定的互联网连接
- **存储**: 10GB+ 可用空间

## ⚡ 一键部署（推荐）

```bash
# 克隆项目（如果还没有）
git clone <repository-url>
cd LLM_RL

# 运行自动化部署脚本
./deploy_ubuntu.sh

# 配置API密钥
nano .env  # 编辑 QWEN_API_KEY

# 验证部署
./verify_deployment.sh

# 启动应用
./start_linux.sh
```

访问 http://localhost:${STREAMLIT_SERVER_PORT:-8501} 开始使用！

## 📝 手动部署步骤

### 1. 系统更新
```bash
sudo apt-get update
sudo apt-get upgrade -y
```

### 2. 安装系统依赖
```bash
# 编译工具和科学计算库
sudo apt-get install -y \
    build-essential cmake swig git curl wget unzip \
    python3 python3-pip python3-venv python3-dev \
    libgomp1 libgfortran5 liblapack3 libblas3 libatlas-base-dev
```

### 3. 创建虚拟环境
```bash
python3 -m venv ~/llm_rl_env
source ~/llm_rl_env/bin/activate
pip install --upgrade pip setuptools wheel
```

### 4. 安装 FMI Library
```bash
# 下载并编译 FMIL
cd /tmp
git clone https://github.com/modelon-community/fmi-library.git
cd fmi-library
mkdir build && cd build
cmake .. -DFMILIB_INSTALL_PREFIX=/usr/local
make -j$(nproc)
sudo make install
sudo ldconfig

# 设置环境变量
echo 'export FMIL_HOME=/usr/local' >> ~/.bashrc
echo 'export LD_LIBRARY_PATH=/usr/local/lib:$LD_LIBRARY_PATH' >> ~/.bashrc
echo 'export PKG_CONFIG_PATH=/usr/local/lib/pkgconfig:$PKG_CONFIG_PATH' >> ~/.bashrc
source ~/.bashrc
```

### 5. 安装 Python 依赖
```bash
source ~/llm_rl_env/bin/activate

# 核心依赖
pip install numpy Cython
pip install torch gymnasium pandas matplotlib plotly streamlit openai python-dotenv loguru requests

# 安装 PyFMI
pip install pyfmi
```

### 6. 配置项目
```bash
# 设置文件权限
chmod 644 *.fmu *.csv
chmod +x *.sh

# 创建日志目录
mkdir -p logs

# 配置环境变量
cp env.example .env
nano .env  # 配置 QWEN_API_KEY
```

### 7. 启动应用
```bash
# 激活环境
source ~/llm_rl_env/bin/activate

# 启动应用
./start_linux.sh
```

## 🔍 验证部署

运行环境检查：
```bash
./check_environment.py
```

运行部署验证：
```bash
./verify_deployment.sh
```

## 🛠️ 应用管理

### 启动应用
```bash
./start_linux.sh
```

### 停止应用
```bash
./start_linux.sh --stop
```

### 重启应用
```bash
./start_linux.sh --restart
```

### 查看状态
```bash
./start_linux.sh --status
```

### 查看日志
```bash
tail -f logs/app.log
```

## 🔧 常见问题

### Q: 权限被拒绝
**A**: 确保使用有 sudo 权限的用户，或联系系统管理员

### Q: 虚拟环境不存在
**A**: 重新运行 `./deploy_ubuntu.sh`

### Q: FMU 加载失败
**A**: 应用会自动切换到模拟模式，不影响基本功能

### Q: 端口被占用
**A**: 修改 `STREAMLIT_SERVER_PORT` 环境变量
```bash
# 检查端口占用
lsof -i :8501

# 使用不同端口
STREAMLIT_SERVER_PORT=8080 ./start_linux.sh

# 或修改 .env 文件
echo "STREAMLIT_SERVER_PORT=9000" >> .env
```

### Q: 内存不足
**A**: 增加系统内存或使用交换文件

## 📚 详细文档

- **[完整部署指南](Doc/UBUNTU_DEPLOYMENT.md)**: 详细的手动部署步骤
- **[故障排除](Doc/TROUBLESHOOTING.md)**: 常见问题解决方案
- **[性能优化](Doc/PERFORMANCE_OPTIMIZATION.md)**: 优化建议

## 🎯 下一步

1. **配置 API 密钥**: 编辑 `.env` 文件
2. **访问应用**: http://localhost:${STREAMLIT_SERVER_PORT:-8501}
3. **开始仿真**: 使用界面进行数据中心控制仿真
4. **查看分析**: 获取 LLM 增强的系统分析

## 📞 获取帮助

如果遇到问题：

1. 运行 `./verify_deployment.sh` 检查环境
2. 查看 `logs/app.log` 中的错误信息
3. 参考 [Ubuntu 部署指南](Doc/UBUNTU_DEPLOYMENT.md)
4. 查看 [故障排除指南](Doc/TROUBLESHOOTING.md)

---

**🎉 部署完成！享受 LLM_RL 的强大功能！**
