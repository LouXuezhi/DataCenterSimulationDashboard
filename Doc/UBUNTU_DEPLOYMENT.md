# Ubuntu 原生部署指南

本文档详细介绍如何在 Ubuntu Linux 系统上部署 LLM_RL 项目，无需 Docker 容器化。

## 📋 系统要求

### 最低系统配置
- **操作系统**: Ubuntu 20.04 LTS 或更新版本
- **CPU**: x86_64 架构，4核以上推荐
- **内存**: 8GB RAM 以上
- **存储**: 10GB 可用磁盘空间
- **网络**: 稳定的互联网连接（下载依赖包）

### 推荐系统配置
- **操作系统**: Ubuntu 22.04 LTS / 24.04 LTS
- **CPU**: 8核以上，支持 AVX2 指令集
- **内存**: 16GB RAM 以上
- **存储**: SSD 存储，50GB 可用空间
- **GPU**: NVIDIA GPU (可选，用于 PyTorch GPU 加速)

### 支持的 Ubuntu 版本
- ✅ Ubuntu 20.04 LTS (Focal Fossa)
- ✅ Ubuntu 22.04 LTS (Jammy Jellyfish)
- ✅ Ubuntu 24.04 LTS (Noble Numbat)

## 🚀 快速部署

### 方法一：自动化脚本（推荐）

```bash
# 1. 克隆项目（如果还没有）
git clone <repository-url>
cd LLM_RL

# 2. 运行自动化部署脚本
chmod +x deploy_ubuntu.sh
./deploy_ubuntu.sh

# 3. 配置环境变量
nano .env  # 编辑API密钥等配置

# 4. 启动应用
./launch.sh
```

### 方法二：手动部署

如果您希望手动控制每个步骤，或自动化脚本遇到问题，请按照以下步骤操作。

## 📝 手动部署步骤

### 步骤 1：系统准备

```bash
# 更新系统
sudo apt-get update
sudo apt-get upgrade -y

# 安装基础工具
sudo apt-get install -y curl wget git unzip build-essential cmake swig pkg-config
```

### 步骤 2：安装系统依赖

```bash
# Python 开发环境
sudo apt-get install -y python3 python3-pip python3-venv python3-dev

# 科学计算库依赖
sudo apt-get install -y libgomp1 libgfortran5 liblapack3 libblas3 libatlas-base-dev

# 可选：图形界面支持（如果需要显示图表）
# sudo apt-get install -y libgtk-3-dev libgirepository1.0-dev
```

### 步骤 3：创建 Python 虚拟环境

```bash
# 创建虚拟环境
python3 -m venv ~/llm_rl_env

# 激活虚拟环境
source ~/llm_rl_env/bin/activate

# 升级 pip
pip install --upgrade pip setuptools wheel
```

### 步骤 4：安装 FMI Library (FMIL)

PyFMI 依赖于 FMI Library，需要从源码编译安装：

```bash
# 创建临时目录
TEMP_DIR=$(mktemp -d)
cd "$TEMP_DIR"

# 下载 FMIL 源码
git clone https://github.com/modelon-community/fmi-library.git
cd fmi-library

# 编译安装
mkdir build && cd build
cmake .. -DFMILIB_INSTALL_PREFIX=/usr/local
make -j$(nproc)
sudo make install

# 更新库缓存
sudo ldconfig

# 清理
cd /
rm -rf "$TEMP_DIR"
```

### 步骤 5：设置环境变量

```bash
# 添加到 ~/.bashrc
echo 'export FMIL_HOME=/usr/local' >> ~/.bashrc
echo 'export LD_LIBRARY_PATH=/usr/local/lib:$LD_LIBRARY_PATH' >> ~/.bashrc
echo 'export PKG_CONFIG_PATH=/usr/local/lib/pkgconfig:$PKG_CONFIG_PATH' >> ~/.bashrc

# 立即生效
source ~/.bashrc
```

### 步骤 6：安装 Python 依赖

```bash
# 激活虚拟环境
source ~/llm_rl_env/bin/activate

# 安装 NumPy（PyFMI 依赖）
pip install numpy

# 安装 Cython（PyFMI 编译依赖）
pip install Cython==0.29.36

# 安装 PyFMI
pip install pyfmi

# 安装核心依赖
pip install torch gymnasium scipy pandas matplotlib plotly streamlit openai python-dotenv loguru requests
```

### 步骤 7：验证安装

```bash
# 激活虚拟环境
source ~/llm_rl_env/bin/activate

# 检查关键组件
python3 -c "
import torch
import pyfmi
import gymnasium as gym
import streamlit
print('✅ 所有依赖安装成功')
"

# 测试 FMU 加载
python3 -c "
import pyfmi as fmi
try:
    model = fmi.load_fmu('./LC_Frontier_5Cabinet_4_17_25.fmu', kind='CS', log_level=0)
    print('✅ FMU 加载成功')
except Exception as e:
    print('⚠️  FMU 加载失败，将使用模拟模式:', str(e))
"
```

### 步骤 8：配置项目

```bash
# 设置文件权限
chmod 644 *.fmu *.csv
chmod +x *.sh

# 创建日志目录
mkdir -p logs

# 创建环境配置文件
cp env.example .env
nano .env  # 编辑配置
```

### 步骤 9：启动应用

```bash
# 激活虚拟环境
source ~/llm_rl_env/bin/activate

# 设置环境变量
export FMIL_HOME=/usr/local
export LD_LIBRARY_PATH=/usr/local/lib:$LD_LIBRARY_PATH

# 启动应用
streamlit run demo_scripts/dashboard_app.py \
    --server.address=0.0.0.0 \
    --server.port=${STREAMLIT_SERVER_PORT:-8501}
```

## 🔧 环境配置

### .env 文件配置

```bash
# LLM API 配置
QWEN_API_KEY=your-qwen-api-key-here
QWEN_BASE_URL=https://dashscope.aliyuncs.com/api/v1/services/aigc/text-generation/generation
QWEN_MODEL=qwen-turbo

# 应用配置
STREAMLIT_SERVER_PORT=8501
STREAMLIT_SERVER_HEADLESS=true
STREAMLIT_SERVER_ADDRESS=0.0.0.0

# FMU 配置
FMU_PATH=./LC_Frontier_5Cabinet_4_17_25.fmu
USE_SIMULATION_MODE=false

# 调试配置
DEBUG=false
LOG_LEVEL=INFO
```

### 获取 Qwen API 密钥

1. 访问 [阿里云 DashScope](https://dashscope.aliyuncs.com/)
2. 注册账号并开通 Qwen 服务
3. 在控制台获取 API Key
4. 将 API Key 填入 `.env` 文件的 `QWEN_API_KEY` 字段

## 🐛 常见问题及解决方案

### 问题 1：FMIL 编译失败

**错误信息**：
```
CMake Error: Could not find CMAKE_C_COMPILER
```

**解决方案**：
```bash
# 安装编译工具
sudo apt-get install -y build-essential cmake
```

### 问题 2：PyFMI 安装失败

**错误信息**：
```
ModuleNotFoundError: No module named 'numpy'
```

**解决方案**：
```bash
# 确保 NumPy 先安装
pip install numpy
pip install Cython==0.29.36
pip install pyfmi
```

### 问题 3：FMU 加载失败

**错误信息**：
```
pyfmi.fmi.FMUException: The FMU contains no binary for this platform
```

**解决方案**：
- 确认 FMU 文件是否包含 Linux 二进制
- 使用模拟模式：设置 `USE_SIMULATION_MODE=true`

### 问题 4：内存不足

**错误信息**：
```
Killed (out of memory)
```

**解决方案**：
```bash
# 检查内存使用
free -h

# 如果内存不足，增加交换空间
sudo fallocate -l 8G /swapfile
sudo chmod 600 /swapfile
sudo mkswap /swapfile
sudo swapon /swapfile
echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab
```

### 问题 5：端口被占用

**错误信息**：
```
OSError: [Errno 48] Address already in use
```

**解决方案**：
```bash
# 检查端口占用
sudo lsof -i :${STREAMLIT_SERVER_PORT:-8501}

# 杀死占用进程或更换端口
STREAMLIT_SERVER_PORT=8502 streamlit run demo_scripts/dashboard_app.py
```

### 问题 6：PyTorch GPU 支持

如果您的系统有 NVIDIA GPU：

```bash
# 安装 CUDA 工具包（根据您的 CUDA 版本）
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118

# 验证 GPU 支持
python3 -c "import torch; print('CUDA available:', torch.cuda.is_available())"
```

## ⚡ 性能优化

### 1. 使用 SSD 存储
- 将项目放在 SSD 磁盘上以提高 I/O 性能

### 2. 内存优化
```bash
# 增加系统内存或使用交换文件
# 监控内存使用
htop
```

### 3. CPU 优化
```bash
# 设置 CPU 频率
sudo apt-get install -y cpufrequtils
sudo cpufreq-set -g performance
```

### 4. Python 优化
```bash
# 使用 PyPy 替代 CPython（可选）
# 启用 JIT 编译器优化
```

### 5. 网络优化
```bash
# 如果在中国大陆，使用国内镜像
pip config set global.index-url https://pypi.tuna.tsinghua.edu.cn/simple
```

## 🔄 更新和维护

### 更新项目代码
```bash
# 拉取最新代码
git pull origin main

# 重新安装依赖（如果 requirements 改变）
source ~/llm_rl_env/bin/activate
pip install -r requirements.txt --upgrade
```

### 更新系统
```bash
# 定期更新系统包
sudo apt-get update
sudo apt-get upgrade -y
```

### 备份重要文件
```bash
# 备份配置和数据
tar -czf backup_$(date +%Y%m%d).tar.gz .env logs/ *.csv
```

### 日志管理
```bash
# 查看应用日志
tail -f logs/app.log

# 清理旧日志
find logs/ -name "*.log" -mtime +30 -delete
```

## 📊 监控和诊断

### 系统监控
```bash
# 安装监控工具
sudo apt-get install -y htop iotop nmon

# 实时监控
htop
```

### 应用监控
```bash
# 检查应用进程
ps aux | grep streamlit

# 检查端口监听
netstat -tlnp | grep ${STREAMLIT_SERVER_PORT:-8501}
```

### 性能分析
```bash
# Python 性能分析
python3 -m cProfile demo_scripts/dashboard_app.py

# 内存使用分析
python3 -m memory_profiler demo_scripts/dashboard_app.py
```

## 🔒 安全配置

### 防火墙配置
```bash
# 允许 Streamlit 端口
sudo ufw allow ${STREAMLIT_SERVER_PORT:-8501}

# 查看防火墙状态
sudo ufw status
```

### 用户权限
```bash
# 创建专用用户（推荐）
sudo useradd -m -s /bin/bash llm_rl
sudo usermod -aG sudo llm_rl

# 切换到专用用户
su - llm_rl
```

### API 密钥安全
- 不要将 `.env` 文件提交到版本控制系统
- 使用强密码的 API 密钥
- 定期轮换 API 密钥

## 📞 获取帮助

如果遇到问题，请：

1. 查看本文档的常见问题部分
2. 检查 `logs/app.log` 中的错误信息
3. 运行 `./deploy_ubuntu.sh --verify` 验证安装
4. 查看项目 GitHub Issues

## 📋 部署清单

- [ ] 系统更新完成
- [ ] 系统依赖安装完成
- [ ] Python 虚拟环境创建
- [ ] FMIL 编译安装
- [ ] Python 依赖安装
- [ ] 环境变量配置
- [ ] 项目文件权限设置
- [ ] 环境配置文件创建
- [ ] API 密钥配置
- [ ] 应用启动测试
- [ ] 功能验证完成

## 🎯 故障排除脚本

创建 `troubleshoot.sh` 脚本快速诊断问题：

```bash
#!/bin/bash
echo "=== 系统信息 ==="
uname -a
lsb_release -a

echo -e "\n=== 内存信息 ==="
free -h

echo -e "\n=== 磁盘空间 ==="
df -h

echo -e "\n=== Python 环境 ==="
source ~/llm_rl_env/bin/activate
python3 --version
pip list | grep -E "(torch|pyfmi|streamlit|gym)"

echo -e "\n=== 关键文件检查 ==="
ls -la *.fmu *.csv .env

echo -e "\n=== 网络连接测试 ==="
curl -I https://dashscope.aliyuncs.com

echo -e "\n=== FMU 测试 ==="
python3 -c "
import pyfmi as fmi
try:
    model = fmi.load_fmu('./LC_Frontier_5Cabinet_4_17_25.fmu', kind='CS', log_level=0)
    print('✅ FMU 加载成功')
except Exception as e:
    print('⚠️  FMU 加载失败:', str(e))
"
```
