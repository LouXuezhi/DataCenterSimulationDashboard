# References文件夹使用指南

本文档详细介绍`References/`文件夹中RL训练、评估脚本以及仿真服务器的使用方法和功能。

## 📁 文件夹结构

```
References/
├── train_multiagent_ca_ppo.py          # 多智能体CA PPO训练脚本
├── train_mh_ma_ca_ppo.py              # 多头多智能体CA PPO训练脚本
├── evaluate_ma_ca_ppo.ipynb           # 多智能体CA PPO评估notebook
├── evaluate_mh_ma_ca_ppo.ipynb        # 多头多智能体CA PPO评估notebook
└── SimulationServer/                   # 仿真服务器架构
    ├── simulation_server/            # FastAPI服务器代码
    ├── simulation/                    # 仿真引擎集成
    ├── models/                        # FMU模型文件
    ├── scripts/                       # 部署和工具脚本
    ├── docker-compose.yml             # Docker编排配置
    └── README.md                      # 服务器使用说明
```

## 🤖 RL模型训练脚本

### train_multiagent_ca_ppo.py

**功能**: 训练多智能体集中式演员-评论家(PPO)模型，用于控制数据中心液冷系统。

**主要组件**:
- **环境**: `SmallFrontierModel` - 基础环境接口
- **智能体**: CDU控制器(CDUCAB)和冷却塔控制器(CT)
- **动作空间**: CDU使用连续动作，CT使用离散动作
- **状态空间**: 基于FMU仿真器的物理状态观测

**关键参数**:
```python
# 训练超参数
max_ep_len = 200                   # 单episode最大步数
max_training_timesteps = int(3e6)   # 最大训练步数
update_timestep = max_ep_len * 1    # 策略更新频率
K_epochs = 50                       # PPO更新轮数
eps_clip = 0.2                      # PPO裁剪参数
gamma = 0.80                        # 折扣因子
lr_actor = 0.0003                   # 演员网络学习率
lr_critic = 0.001                   # 评论家网络学习率

# 环境配置
reward_fn_version = 2               # 奖励函数版本
exogen_gen_v = 2                    # 外部变量生成器版本
run_num_pretrained = 3              # 预训练模型编号
```

**使用方法**:
```bash
cd LLM_RL/References
python train_multiagent_ca_ppo.py
```

**训练流程**:
1. 初始化环境和智能体
2. 配置TensorBoard日志记录
3. 运行PPO训练循环:
   - 收集经验数据
   - 计算优势函数
   - 更新策略网络
   - 保存最佳模型权重
4. 定期保存模型检查点

**输出**:
- 训练日志 (控制台输出)
- TensorBoard日志 (用于可视化训练过程)
- 模型权重文件 (`.pth`格式)
- 最佳模型保存在 `MA_CA_PPO_preTrained/SmallFrontierModel/`

### train_mh_ma_ca_ppo.py

**功能**: 训练多头多智能体集中式演员-评论家(PPO)模型，具有分层动作空间。

**主要差异** (相对于基础版本):
- **环境**: `MH_SmallFrontierModel` - 多头环境接口
- **动作空间**: 分层结构
  - CDU: `top-level` (2维连续) + `valve-level` (3维连续)
  - CT: 离散动作空间 (9个选项)
- **训练参数**: 更长的训练时间 (5e6 vs 3e6步)

**分层动作结构**:
```python
# CDU动作空间 (每个机柜)
cdu_action = {
    'top-level': [temp_setpoint, pump_speed],      # 高层控制
    'valve-level': [valve1, valve2, valve3]        # 阀门控制
}

# CT动作空间
ct_action = discrete_value  # 0-8之间的整数
```

**使用方法**:
```bash
cd LLM_RL/References
python train_mh_ma_ca_ppo.py
```

**输出**: 模型权重保存在 `MH_MA_CA_PPO_preTrained/MH_SmallFrontierModel/`

## 📊 RL模型评估脚本

### evaluate_ma_ca_ppo.ipynb

**功能**: 评估训练好的多智能体CA PPO模型性能。

**评估流程**:
1. **模型加载**: 从预训练目录加载PPO模型权重
2. **环境初始化**: 配置与训练时相同的环境参数
3. **评估执行**: 运行多个episode，收集性能指标
4. **结果分析**: 计算平均奖励、温度稳定性、能效指标

**关键配置**:
```python
env_name = "SmallFrontierModel"
max_ep_len = 2500                  # 评估episode长度
evaluation_budget = 10000          # 评估预算
reward_shaping_version = "reward_shaping_v2"
run_num_pretrained = 3
exogen_gen_v = 2
```

**评估指标**:
- **累积奖励**: 整体控制性能
- **温度稳定性**: 各机柜温度的标准差
- **功率消耗**: 总能耗和冷却塔功率
- **控制动作**: 阀门开度和泵转速分布

**输出**:
- 性能指标统计
- 时间序列图表 (温度、功率、控制动作)
- 直方图分析 (分布特征)
- CSV格式的结果数据

### evaluate_mh_ma_ca_ppo.ipynb

**功能**: 评估多头多智能体CA PPO模型。

**主要差异**:
- 使用 `MH_SmallFrontierModel` 环境
- 分层动作空间评估
- 更长的评估时间窗口

**评估输出**: 包含分层控制结构的详细性能分析

## 🌐 SimulationServer仿真服务器

### 架构概述

SimulationServer是一个完整的REST API服务器，用于运行和查询数据中心数字孪生仿真结果。

**核心组件**:
- **FastAPI服务器**: 提供REST API接口
- **RAPS仿真引擎**: 实际执行仿真计算
- **FMU模型**: Modelica物理模型 (Frontier数据中心模型)
- **Druid数据库**: 时序数据存储和查询
- **Kafka消息队列**: 异步任务处理
- **Docker容器化**: 完整部署方案

### API接口

#### 主要端点

**仿真控制**:
- `POST /simulation/run`: 启动新仿真任务
- `GET /simulation/list`: 列出所有仿真任务
- `GET /simulation/{id}`: 获取特定仿真状态

**数据查询**:
- `GET /simulation/{id}/cooling/cdu`: 查询CDU冷却数据
- `GET /simulation/{id}/cooling/cep`: 查询CEP冷却数据
- `GET /simulation/{id}/scheduler/jobs`: 查询调度作业数据
- `GET /simulation/{id}/scheduler/system`: 查询系统调度数据
- `GET /simulation/{id}/power`: 查询功率历史数据

#### 数据模型

**Sim**: 仿真任务对象
```json
{
  "id": "simulation_id",
  "status": "running|completed|failed",
  "config": {...},
  "created_at": "timestamp",
  "updated_at": "timestamp"
}
```

**CoolingSimCDU**: CDU冷却数据
```json
{
  "timestamp": "datetime",
  "cabinet_id": "cdu-cabinet-1",
  "temperature": 25.5,
  "flow_rate": 100.0,
  "pressure": 2.1
}
```

### 部署方式

#### 本地部署

**环境要求**:
- Python 3.8+
- Docker & Docker Compose
- 至少16GB RAM (推荐32GB)
- Git (用于子模块)

**部署步骤**:
```bash
cd LLM_RL/References/SimulationServer

# 初始化RAPS子模块
git submodule update --init --recursive

# 下载FMU模型 (可选)
# 将FMU文件放入 models/ 目录

# 本地启动
./scripts/launch_local.sh
```

**服务地址**:
- API服务器: http://localhost:8080
- Druid UI: http://localhost:8888
- API文档: http://localhost:8080/docs

#### 生产部署

```bash
# 生产环境部署
./scripts/deploy.sh prod
```

### FMU模型集成

**支持的模型**:
- `LC_Frontier_5Cabinet_4_17_25.fmu`: Frontier数据中心5机柜模型
- 其他OLCF系统模型 (需要访问权限)

**模型配置**:
- 放置在 `models/` 目录
- 自动检测和加载
- 支持热插拔

### 数据存储

**Druid配置**:
- 时序数据优化存储
- 支持复杂查询和聚合
- 自动数据摄取管道

**Kafka集成**:
- 异步仿真结果处理
- 解耦仿真执行和数据存储
- 支持高并发查询

### 使用示例

#### 启动仿真

```python
import requests

# 配置仿真参数
sim_config = {
    "system": "frontier",
    "workload": "sample_workload",
    "duration": "1h",
    "cooling": True,
    "power": True,
    "scheduler": True
}

# 启动仿真
response = requests.post("http://localhost:8080/simulation/run",
                        json=sim_config)
sim_id = response.json()["id"]
```

#### 查询结果

```python
# 查询冷却数据
cooling_data = requests.get(
    f"http://localhost:8080/simulation/{sim_id}/cooling/cdu",
    params={
        "start": "2024-01-01T00:00:00Z",
        "end": "2024-01-01T01:00:00Z",
        "granularity": "1m"
    }
).json()
```

## 🔗 与RL模型的集成

### RL训练数据来源

1. **FMU仿真器**: 提供真实物理模型作为环境
2. **SimulationServer**: 可作为数据源提供历史数据
3. **实时评估**: 使用服务器API进行在线评估

### 模型部署流程

1. **训练**: 使用本地FMU环境训练RL模型
2. **评估**: 在SimulationServer上进行大规模评估
3. **部署**: 将训练好的模型集成到服务器中
4. **监控**: 通过API实时监控模型性能

### 性能对比

| 组件 | 本地训练 | SimulationServer | 优势 |
|------|----------|------------------|------|
| FMU模型 | ✅ 直接加载 | ✅ 容器化部署 | 环境一致性 |
| 数据存储 | 本地文件 | Druid + Kafka | 可扩展性 |
| 并发评估 | 单进程 | 多实例 | 高吞吐量 |
| 历史回放 | ❌ | ✅ | 数据分析 |

## 🛠️ 开发和扩展

### 自定义RL算法

1. 修改训练脚本中的智能体配置
2. 实现新的奖励函数版本
3. 添加自定义观测特征

### 扩展仿真模型

1. 在 `models/` 目录添加新的FMU文件
2. 更新SimulationServer配置
3. 修改API端点以支持新模型

### 性能优化

1. **训练加速**: 使用GPU训练，调整批次大小
2. **评估并行**: 多进程评估，分布式仿真
3. **数据压缩**: 优化Druid存储配置

## 📋 故障排除

### 常见问题

**FMU加载失败**:
```bash
# 检查FMU文件是否存在
ls -la models/*.fmu

# 检查文件权限
chmod 644 models/*.fmu
```

**Druid连接失败**:
```bash
# 检查Druid服务状态
docker-compose ps

# 重启Druid服务
docker-compose restart druid
```

**RL模型加载失败**:
```bash
# 检查模型文件路径
ls -la MA_CA_PPO_preTrained/SmallFrontierModel/

# 验证PyTorch版本兼容性
python -c "import torch; print(torch.__version__)"
```

## 🔄 更新和维护

### 代码更新

```bash
# 更新主仓库
git pull origin main

# 更新子模块
git submodule update --remote
```

### 数据更新

```bash
# 下载最新数据集
./scripts/fetch.sh

# 重新摄取Druid数据
# 在Druid UI中提交摄取任务
```

---

**注意**: SimulationServer需要访问权限获取某些FMU模型文件。如需商业部署，请联系相关团队获取必要的模型文件和访问权限。
