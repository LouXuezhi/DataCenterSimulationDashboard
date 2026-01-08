# 快速入门指南

## 🚀 5分钟上手Sustain-LC LLM演示

### 步骤1：环境准备 (2分钟)

```bash
# 1. 项目已在当前目录 LLM_RL/

# 2. 创建环境
conda env create -f environment.yml
conda activate sustain-lc

# 3. 设置API密钥
export OPENAI_API_KEY="your-openai-api-key-here"
```

### 步骤2：运行基础演示 (3分钟)

```python
# 创建演示脚本 demo.py
from frontier_env import SmallFrontierModel
import numpy as np
import openai

# 初始化环境
env = SmallFrontierModel(exogen_gen_v=2, use_reward_shaping='reward_shaping_v2')
obs = env.reset()

# 简单控制策略
def simple_control(obs):
    actions = {}
    for i in range(1, 6):
        actions[f'cdu-cabinet-{i}'] = np.array([0.0, 0.5, 0.5, 0.5, 0.5])
    actions['cooling-tower-1'] = 4
    return actions

# LLM分析函数
def analyze_system(obs, step):
    prompt = f"分析数据中心状态：第{step}步，机柜温度约{np.mean([obs[f'cdu-cabinet-{i}'][0] for i in range(1,6)])-273.15:.1f}°C，请给出简短建议。"
    try:
        response = openai.ChatCompletion.create(
            model="gpt-3.5-turbo",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=100
        )
        return response['choices'][0]['message']['content']
    except:
        return "LLM分析失败"

# 运行演示
for step in range(10):
    actions = simple_control(obs)
    obs, rewards, done, info = env.step(actions)

    if step % 3 == 0:
        analysis = analyze_system(obs, step)
        print(f"步骤{step}: {analysis}")

print("✅ 演示完成！")
```

```bash
# 运行演示
python demo.py
```

### 步骤3：查看可视化结果

```python
# 创建可视化脚本
import matplotlib.pyplot as plt
from frontier_env import SmallFrontierModel
import numpy as np

env = SmallFrontierModel(exogen_gen_v=2, use_reward_shaping='reward_shaping_v2')
obs = env.reset()

temperatures = []
powers = []

for step in range(50):
    actions = {f'cdu-cabinet-{i}': np.array([0.0, 0.5, 0.5, 0.5, 0.5]) for i in range(1,6)}
    actions['cooling-tower-1'] = 4

    obs, rewards, done, info = env.step(actions)

    # 收集数据
    temp = np.mean([obs[f'cdu-cabinet-{i}'][0]-273.15 for i in range(1,6)])
    power = sum([obs[f'cdu-cabinet-{i}'][0] for i in range(1,6)])
    temperatures.append(temp)
    powers.append(power)

# 绘图
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4))

ax1.plot(temperatures)
ax1.set_title('机柜温度趋势')
ax1.set_ylabel('温度 (°C)')

ax2.plot(powers)
ax2.set_title('总功率消耗')
ax2.set_ylabel('功率 (W)')

plt.tight_layout()
plt.savefig('demo_results.png')
plt.show()

print("✅ 可视化完成，结果保存至 demo_results.png")
```

## 🎯 核心概念速览

### 环境组成
- **5个机柜(CDU)**: 每个控制温度、泵速、阀门开度
- **1个冷却塔(CT)**: 控制水离开温度设定点
- **FMU仿真**: 基于Modelica的高保真物理模型

### 控制变量
```python
# CDU动作空间 (5维)
cdu_action = [
    supply_temp,      # 冷却剂供应温度 (-1~1)
    pump_speed,       # 泵转速 (-1~1)
    valve1_pos,       # 阀门1开度 (-1~1)
    valve2_pos,       # 阀门2开度 (-1~1)
    valve3_pos        # 阀门3开度 (-1~1)
]

# CT动作空间 (离散9个选项)
ct_action = 4  # 0-8之间的整数，对应不同温度设定点
```

### 奖励函数
- **温度控制**: 惩罚偏离目标温度
- **能效优化**: 考虑功率消耗
- **控制稳定性**: 奖励平滑的控制动作

## 🛠️ 故障排除

### 常见问题

**问题**: `ModuleNotFoundError: No module named 'pyfmi'`
```bash
pip install pyfmi
# 或
conda install -c conda-forge pyfmi
```

**问题**: `FMU file not found`
```bash
ls -la LC_Frontier_5Cabinet_4_17_25.fmu
# 确保FMU文件存在于项目根目录
```

**问题**: `OpenAI API 认证失败`
```bash
# 重新设置API密钥
export OPENAI_API_KEY="sk-your-correct-key-here"

# 测试连接
python -c "
import openai
openai.api_key='$OPENAI_API_KEY'
print('API密钥有效')
"
```

## 🚀 下一步

### 学习路径

1. **基础理解** (当前)
   - ✅ 环境安装
   - ✅ 基础演示
   - ✅ 简单可视化

2. **进阶功能** (下一步)
   - [ ] 加载预训练RL模型
   - [ ] 实现智能控制策略
   - [ ] 添加LLM深度分析

3. **完整应用** (最终目标)
   - [ ] 构建实时仪表盘
   - [ ] 部署生产环境
   - [ ] 性能优化

### 推荐资源

- 📖 **[完整文档](../README.md)**: 详细的方案说明
- 🔧 **[API参考](API_REFERENCE.md)**: 编程接口文档
- 📊 **[使用示例](USAGE_EXAMPLES.md)**: 更多实际案例和演示脚本
- 🚀 **[部署指南](DEPLOYMENT_GUIDE.md)**: 生产环境部署
- 🐛 **[故障排除](TROUBLESHOOTING.md)**: 常见问题解决方案
- ⚡ **[性能优化](PERFORMANCE_OPTIMIZATION.md)**: 优化建议和技巧

---

## 💡 快速提示

- **开始小**: 先用少量时间步测试基本功能
- **逐步增加**: 确认每一步正常后再添加复杂功能
- **善用日志**: 启用详细日志帮助调试问题
- **性能监控**: 定期检查内存和CPU使用情况

## 🎉 恭喜完成！

您已经成功运行了第一个Sustain-LC LLM集成演示。现在您可以：

- 探索更多高级功能
- 定制控制策略
- 集成不同的LLM模型
- 构建自己的智能监控系统

有什么问题？查看[故障排除指南](TROUBLESHOOTING.md)或在GitHub上提出Issue。
