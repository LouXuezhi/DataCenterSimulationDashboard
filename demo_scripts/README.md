# 仿真+Qwen LLM分析仪表盘

一个轻量级的演示平台，用于运行数据中心液冷系统仿真并集成Qwen大语言模型进行智能分析。

## 🚀 快速开始

### 1. 环境准备

```bash
# 确保你有有效的Qwen API密钥
# 复制环境变量模板
cp ../env.example ../.env

# 编辑.env文件，设置你的API密钥
# QWEN_API_KEY=your_actual_api_key_here

# 可选：自定义端口（默认为8501）
# DASHBOARD_PORT=8080
```

### 2. 一键运行演示

```bash
# 从项目根目录运行
./demo_scripts/demo_run.sh
```

脚本会自动：
- 构建Docker镜像
- 启动容器化服务
- 等待服务就绪
- 打开浏览器访问仪表盘

### 3. 手动运行

如果你不想使用一键脚本，可以手动操作：

```bash
# 构建镜像
docker-compose build

# 启动服务
docker-compose up -d

# 查看日志
docker-compose logs -f

# 停止服务
docker-compose down
```

## 🎯 使用指南

### 仪表盘功能

1. **控制面板**
   - 开始/停止仿真
   - 选择控制策略（rule_based/random）
   - 设置最大步数和LLM分析间隔
   - 重置仿真环境

2. **实时监控**
   - 机柜温度趋势图
   - 功率消耗分析图
   - 实时状态指标

3. **智能分析**
   - 自动LLM系统分析
   - 手动触发分析
   - 分析历史记录

4. **详细数据**
   - 原始仿真数据表格
   - CSV导出功能
   - 调试信息查看

## 🔧 调试与故障排查

### 单元测试

验证单个仿真步骤是否正常工作：

```bash
# 运行单元测试
python demo_scripts/run_sim.py --mode unit

# 预期输出：
# ✅ Unit test passed!
# - 观测数据结构正确
# - 动作执行成功
# - LLM连接正常
```

### 集成测试

运行多步仿真并验证整体功能：

```bash
# 基本集成测试（10步，带LLM）
python demo_scripts/run_sim.py --mode eval --steps 10

# 性能测试（50步，不带LLM）
python demo_scripts/run_sim.py --mode eval --steps 50 --no-llm

# 随机策略测试
python demo_scripts/run_sim.py --mode eval --steps 20 --strategy random --save-csv
```

### LLM连接测试

单独测试Qwen API连接：

```bash
# 测试API连接
python demo_scripts/run_sim.py --mode llm-test

# 预期输出：
# ✅ LLM client connection test passed
```

### 容器内调试

如果仪表盘在容器中出现问题：

```bash
# 进入容器
docker-compose exec dashboard bash

# 在容器内运行测试
python demo_scripts/run_sim.py --mode unit

# 查看容器日志
docker-compose logs dashboard

# 查看系统日志
tail -f logs/dashboard.log
```

### 常见问题

#### 1. FMU文件加载失败

**症状**: `FMU file not found` 或 `Error loading FMU file`

**解决方案**:
```bash
# 检查FMU文件是否存在
ls -la LC_Frontier_5Cabinet_4_17_25.fmu

# 确保文件在项目根目录
# 如果在容器中，确保Dockerfile正确复制了FMU文件
```

#### 2. Qwen API连接失败

**症状**: LLM分析显示"API Error"或超时

**解决方案**:
```bash
# 检查API密钥
echo $QWEN_API_KEY

# 测试连接
python demo_scripts/run_sim.py --mode llm-test

# 检查网络连接
curl -I https://dashscope.aliyuncs.com

# 检查API密钥是否正确
```

#### 3. 内存不足

**症状**: 容器崩溃或仿真运行缓慢

**解决方案**:
```bash
# 增加Docker内存限制
# 在docker-compose.yml中添加：
# services:
#   dashboard:
#     deploy:
#       resources:
#         limits:
#           memory: 4G
#         reservations:
#           memory: 2G

# 或者减少仿真步数
# 在仪表盘中设置更小的最大步数
```

#### 4. Streamlit连接问题

**症状**: 浏览器无法访问 http://localhost:8501

**解决方案**:
```bash
# 检查端口映射
docker-compose ps

# 检查容器状态
docker-compose logs dashboard | grep "streamlit"

# 重启服务
docker-compose restart dashboard

# 检查端口占用
lsof -i :8501
```

## 📊 性能监控

### 单步执行时间

仪表盘会显示每次仿真步骤的执行时间：
- **仿真时间**: FMU模型计算耗时
- **LLM延迟**: Qwen API响应时间
- **总响应时间**: 完整步骤耗时

### 资源使用

```bash
# 查看容器资源使用
docker stats

# 查看系统资源
top -p $(pgrep -f streamlit)
```

## 🔄 开发与扩展

### 添加新的控制策略

在 `dashboard_app.py` 中修改 `generate_*_actions()` 函数：

```python
def generate_custom_actions():
    """实现你的自定义控制策略"""
    actions = {}
    # 你的控制逻辑
    return actions
```

### 自定义LLM提示

在 `llm_client.py` 中修改 `_build_analysis_prompt()` 方法：

```python
def _build_analysis_prompt(self, data, context):
    # 自定义分析提示
    prompt = f"基于以下数据进行专业分析：{data}..."
    return prompt
```

### 添加新的可视化

在 `dashboard_app.py` 的 `display_results()` 函数中添加新的图表：

```python
# 添加自定义图表
with tab:
    st.subheader("📈 自定义指标")
    # 你的图表代码
```

## 🐳 Docker优化说明

### 构建优化

本项目已实现以下Docker构建优化：

#### 镜像源优化
- **apt源**: 使用清华大学镜像源加速系统包下载
- **PyPI源**: 使用清华大学PyPI镜像加速Python包安装
- **备选方案**: 如需其他镜像源，可修改Dockerfile中的sed命令

#### 缓存优化
- **BuildKit**: 默认启用Docker BuildKit以获得更好的层缓存
- **.dockerignore**: 排除不必要的文件，减少构建上下文
- **分层构建**: 系统依赖、Python依赖、应用代码分离构建

#### 构建命令
```bash

--demo: 一并运行
无demo: 只构建不运行
# 方式1：高级构建选项（支持多镜像源）
./build.sh tsinghua --demo               # 清华大学镜像（默认）
./build.sh ustc --demo                  # 中科大镜像
./build.sh sjtu --demo                  # 上海交大镜像
./build.sh official --demo               # 官方镜像

# PyPI镜像单独控制
./build.sh tsinghua --pypi-official  # 清华apt + 官方PyPI
./build.sh ustc --pypi-tsinghua      # 中科大apt + 清华PyPI

# 完整演示模式（构建+运行+检查）
./build.sh --demo                  # 使用默认镜像的完整演示
./build.sh ustc --demo             # 使用中科大镜像的完整演示

# 方式3：手动构建（已开启BuildKit）
DOCKER_BUILDKIT=1 docker-compose build --parallel

# 构建选项
./build.sh tsinghua --no-cache    # 强制重新构建
./build.sh tsinghua --parallel    # 并行构建
./build.sh tsinghua --no-buildkit # 禁用BuildKit
```

#### 🔄 重复构建处理
```bash
# 清理环境（推荐在重复构建前运行）
./cleanup.sh                        # 交互式清理脚本

# 或手动清理
docker-compose down                 # 停止容器
docker system prune -f             # 清理系统
lsof -ti :${DASHBOARD_PORT:-8501} | xargs kill -9  # 释放端口

# 然后重新构建
./build.sh --demo
```

#### 性能对比
- **首次构建**: ~5-8分钟（网络条件相关）
- **增量构建**: ~30秒-2分钟（依赖变更情况）
- **镜像大小**: ~800MB（优化后）

### 故障排除

#### 镜像源问题
如果清华镜像不可用，可切换到中科大镜像：
```bash
# 使用构建脚本切换镜像
./build.sh ustc                    # 使用中科大apt和PyPI镜像
./build.sh tsinghua --pypi-official # 清华apt镜像 + 官方PyPI
./build.sh official                # 全部使用官方源
```

#### PyPI包版本问题
如果遇到特定包版本不存在于镜像源中的问题：
```bash
# 方案1：使用官方PyPI源
./build.sh tsinghua --pypi-official

# 方案2：检查并调整requirements.txt中的版本要求
# 例如：将 pyfmi>=2.11.0 改为 pyfmi>=2.0.0
```

#### 重复构建冲突
如果重复构建时遇到端口占用或容器冲突：
```bash
# 方案1：使用清理脚本（推荐）
./cleanup.sh

# 方案2：手动清理
docker-compose down
docker system prune -f
lsof -ti :${DASHBOARD_PORT:-8501} | xargs kill -9  # 释放端口

# 方案3：强制重新构建
./build.sh --demo --no-cache
```

#### 端口配置
如果需要使用不同端口运行服务：
```bash
# 编辑.env文件
echo "DASHBOARD_PORT=8080" >> ../.env

# 或者直接设置环境变量
export DASHBOARD_PORT=8080
./build.sh --demo

# 服务将在 http://localhost:8080 访问
```

#### 依赖顺序问题
如果遇到"ModuleNotFoundError: No module named 'numpy'"错误：
- ✅ **已修复**: requirements.txt已重新排序，确保numpy在pyfmi之前安装
- **原因**: PyFMI的setup.py找不到numpy包，Docker层缓存导致依赖不可见
- **修复**: 将所有Python包安装移至单个RUN命令，确保依赖可见性
- **验证**: 运行 `./test_requirements.sh` 检查依赖顺序

#### BuildKit缓存问题
```bash
# 清理BuildKit缓存
docker builder prune -f

# 强制重新构建
DOCKER_BUILDKIT=1 docker-compose build --no-cache
```

## 🛡️ 安全注意事项

- API密钥不会记录在日志中
- 所有敏感信息通过环境变量传递
- 容器运行在隔离环境中
- 建议定期轮换API密钥

## 📞 技术支持

如果遇到问题，请按以下顺序排查：

1. 查看容器日志：`docker-compose logs`
2. 运行单元测试：`python demo_scripts/run_sim.py --mode unit`
3. 检查环境变量：`docker-compose exec dashboard env | grep QWEN`
4. 查看系统日志：`tail -f logs/dashboard.log`

如问题持续，请提供：
- 完整的错误信息
- 环境信息（OS、Docker版本）
- 相关日志片段
