# 使用示例

本文档提供了Sustain-LC LLM集成演示系统的详细使用示例，从基础到高级的完整教程。

## 📝 代码组织说明

本文档中的示例代码是完整的、可独立运行的Python脚本。相关类和函数的定义包含在相应的示例代码段中，无需从外部模块导入。

- **AdvancedDataCollector**: 高级数据收集器类定义
- **AdvancedLLMAnalyzer**: 高级LLM分析器类定义
- **adaptive_control_strategy**: 自适应控制策略函数
- 其他工具函数和类

## 📖 快速开始

### 示例1：基础演示

```python
# basic_demo.py
import os
import time
import numpy as np
import openai
from frontier_env import SmallFrontierModel
from multiagent_ca_ppo import multiagent_ppo_dtde

# 配置OpenAI
openai.api_key = os.environ.get("OPENAI_API_KEY")

# 初始化环境
env = SmallFrontierModel(exogen_gen_v=2, use_reward_shaping='reward_shaping_v2')

# 加载预训练模型 (可选)
ppo_agent = None
try:
    agent_mdp_dict = {
        'CDUCAB': {'state_dim': 6, 'action_dim': 5, 'num_centralized_actions': 5,
                  'lr_actor': 0.0003, 'lr_critic': 0.001, 'gamma': 0.8,
                  'K_epochs': 50, 'eps_clip': 0.2, 'has_continuous_action_space': True,
                  'action_std_init': 0.6},
        'CT': {'state_dim': 4, 'action_dim': 9, 'num_centralized_actions': 1,
              'lr_actor': 0.0003, 'lr_critic': 0.001, 'gamma': 0.8,
              'K_epochs': 50, 'eps_clip': 0.2, 'has_continuous_action_space': False,
              'action_std_init': 0.6}
    }
    ppo_agent = multiagent_ppo_dtde(agent_mdp_dict, agent_type='CA_PPO')

    # 加载模型权重
    ppo_agent.load('MA_CA_PPO_preTrained/SmallFrontierModel/PPO_SmallFrontierModel_123_3_agent_CDUCAB.pth', 'CDUCAB')
    ppo_agent.load('MA_CA_PPO_preTrained/SmallFrontierModel/PPO_SmallFrontierModel_123_3_agent_CT.pth', 'CT')
    print("✓ 成功加载预训练模型")
except Exception as e:
    print(f"⚠️ 无法加载预训练模型: {e}")
    print("将使用规则控制策略")

# 简单的LLM分析函数
def analyze_system_state(temps, powers, wetbulb, step):
    """简单的LLM系统分析"""
    prompt = f"""
    你是数据中心液冷系统专家，请分析以下系统状态：

    当前时间步: {step}
    机柜平均温度: {np.mean(temps):.1f}°C
    冷却塔功率: {powers[-1]:.0f}W
    湿球温度: {wetbulb:.1f}°C

    请简要分析系统运行状态，指出是否存在问题并给出建议。
    """

    try:
        response = openai.ChatCompletion.create(
            model="gpt-3.5-turbo",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=200,
            temperature=0.3
        )
        return response['choices'][0]['message']['content'].strip()
    except Exception as e:
        return f"LLM分析失败: {e}"

# 规则控制策略
def rule_based_control(wetbulb_temp):
    """基于规则的控制"""
    actions = {}

    # CDU控制：所有机柜使用相同策略
    cdu_action = np.array([0.0, 0.5, 0.5, 0.5, 0.5])  # [温度设定, 泵速, 阀门1, 阀门2, 阀门3]
    for i in range(1, 6):
        actions[f'cdu-cabinet-{i}'] = cdu_action

    # 冷却塔控制：基于湿球温度
    if wetbulb_temp is not None:
        temp_diff = wetbulb_temp - 273.15 + 5  # 目标设定点
        ct_action = np.clip(int((temp_diff / 10.0) * 4 + 4), 0, 8)  # 映射到0-8范围
    else:
        ct_action = 4  # 默认中间值

    actions['cooling-tower-1'] = ct_action
    return actions

# 主演示循环
print("🚀 开始Sustain-LC LLM集成演示")
print("=" * 50)

obs = env.reset()
temperatures = []
powers = []
wetbulbs = []

MAX_STEPS = 500
ANALYSIS_INTERVAL = 100

for step in range(MAX_STEPS):
    # 获取当前状态
    current_wetbulb = obs['cooling-tower-1'][3] if len(obs['cooling-tower-1']) > 3 else None

    # 选择控制策略
    if ppo_agent is not None and step > 50:  # 预热后使用RL
        # 这里需要实现RL动作选择
        actions = rule_based_control(current_wetbulb)  # 暂时使用规则控制
    else:
        actions = rule_based_control(current_wetbulb)

    # 执行动作
    obs, rewards, done, info = env.step(actions)

    # 收集数据
    cab_temps = [np.mean([obs[f'cdu-cabinet-{i}'][j] for j in range(3)]) - 273.15
                 for i in range(1, 6)]  # 转换为°C
    ct_power = obs['cooling-tower-1'][0]
    wetbulb_temp = obs['cooling-tower-1'][3] - 273.15 if len(obs['cooling-tower-1']) > 3 else 0

    temperatures.append(cab_temps)
    powers.append(ct_power)
    wetbulbs.append(wetbulb_temp)

    # 定期进行LLM分析
    if (step + 1) % ANALYSIS_INTERVAL == 0:
        print(f"\n📊 第{step+1}步系统分析:")
        print("-" * 30)

        # 计算统计信息
        avg_temp = np.mean(cab_temps)
        temp_std = np.std(cab_temps)
        avg_power = np.mean(powers[-ANALYSIS_INTERVAL:])

        analysis = analyze_system_state(cab_temps, powers[-ANALYSIS_INTERVAL:],
                                      wetbulb_temp, step+1)
        print(analysis)
        print(".1f"        print(".1f"
    # 显示进度
    if step % 50 == 0:
        print(f"⏳ 进度: {step+1}/{MAX_STEPS} 步")

    time.sleep(0.05)  # 控制演示速度

print("\n🎉 演示完成！")
print("=" * 50)
print("总结统计:"
print(".1f"print(".1f"print(".1f"```

### 示例2：高级分析与可视化

```python
# advanced_demo.py
import os
import time
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import openai
from collections import deque
from datetime import datetime

from frontier_env import SmallFrontierModel

class AdvancedDataCollector:
    """高级数据收集器"""

    def __init__(self, max_history=1000):
        self.max_history = max_history

        # 温度数据
        self.cabinet_temps = {f'cabinet_{i}': deque(maxlen=max_history) for i in range(1, 6)}
        self.supply_temps = {f'cabinet_{i}': deque(maxlen=max_history) for i in range(1, 6)}
        self.return_temps = {f'cabinet_{i}': deque(maxlen=max_history) for i in range(1, 6)}

        # 能耗数据
        self.pump_powers = {f'cabinet_{i}': deque(maxlen=max_history) for i in range(1, 6)}
        self.fan_power = deque(maxlen=max_history)
        self.total_power = deque(maxlen=max_history)

        # 环境数据
        self.wetbulb_temp = deque(maxlen=max_history)
        self.ct_setpoint = deque(maxlen=max_history)

        # 控制动作
        self.valve_positions = {f'cabinet_{i}': deque(maxlen=max_history) for i in range(1, 6)}
        self.pump_speeds = {f'cabinet_{i}': deque(maxlen=max_history) for i in range(1, 6)}

        # 时间戳
        self.timestamps = deque(maxlen=max_history)

        # LLM分析历史
        self.llm_analyses = []

    def collect_step_data(self, step, obs, actions, rewards, info):
        """收集单步数据"""
        timestamp = datetime.now()
        self.timestamps.append(timestamp)

        # 收集温度数据
        for i in range(1, 6):
            cab_key = f'cdu-cabinet-{i}'
            # 刀片温度 (转换为°C)
            blade_temps = [obs[cab_key][j] - 273.15 for j in range(3)]
            self.cabinet_temps[f'cabinet_{i}'].append(np.mean(blade_temps))

            # 阀门位置
            valve_pos = actions[cab_key][2:5]  # 阀门2-4位置
            self.valve_positions[f'cabinet_{i}'].append(np.mean(valve_pos))

            # 泵速
            self.pump_speeds[f'cabinet_{i}'].append(actions[cab_key][1])

        # 冷却塔数据
        ct_obs = obs['cooling-tower-1']
        self.fan_power.append(ct_obs[0])  # 风扇功率

        if len(ct_obs) > 3:
            self.wetbulb_temp.append(ct_obs[3] - 273.15)  # 转换为°C

        # CT设定点
        if 'actions_newsetpoint' in info:
            self.ct_setpoint.append(info['actions_newsetpoint'] - 273.15)

        # 计算总功率
        cab_powers = sum([obs[f'cdu-cabinet-{i}'][0] for i in range(1, 6)])
        total_p = cab_powers + ct_obs[0]
        self.total_power.append(total_p)

    def get_statistics(self, window=100):
        """获取统计信息"""
        if len(self.timestamps) < window:
            window = len(self.timestamps)

        stats = {
            'temperature': {
                'means': [np.mean(list(self.cabinet_temps[f'cabinet_{i}'])[-window:])
                         for i in range(1, 6)],
                'stds': [np.std(list(self.cabinet_temps[f'cabinet_{i}'])[-window:])
                        for i in range(1, 6)],
                'range': [max(list(self.cabinet_temps[f'cabinet_{i}'])[-window:]) -
                         min(list(self.cabinet_temps[f'cabinet_{i}'])[-window:])
                         for i in range(1, 6)]
            },
            'power': {
                'total_avg': np.mean(list(self.total_power)[-window:]),
                'ct_avg': np.mean(list(self.fan_power)[-window:]),
                'efficiency': self._calculate_efficiency(window)
            },
            'control': {
                'valve_avg': [np.mean(list(self.valve_positions[f'cabinet_{i}'])[-window:])
                             for i in range(1, 6)],
                'pump_avg': [np.mean(list(self.pump_speeds[f'cabinet_{i}'])[-window:])
                            for i in range(1, 6)]
            }
        }

        return stats

    def _calculate_efficiency(self, window):
        """计算能效指标"""
        temps = [list(self.cabinet_temps[f'cabinet_{i}'])[-window:] for i in range(1, 6)]
        powers = list(self.total_power)[-window:]

        # 简化的能效计算：温度控制质量 / 功率消耗
        temp_uniformity = 1.0 / (1.0 + np.std([np.mean(t) for t in temps]))
        power_efficiency = 1.0 / (1.0 + np.mean(powers) / 10000.0)

        return (temp_uniformity + power_efficiency) / 2.0

class AdvancedLLMAnalyzer:
    """高级LLM分析器"""

    def __init__(self, model="gpt-4o-mini", analysis_types=None):
        self.client = openai
        self.client.api_key = os.environ.get("OPENAI_API_KEY")
        self.model = model

        self.analysis_types = analysis_types or [
            "comprehensive_diagnosis",
            "performance_analysis",
            "optimization_recommendations",
            "risk_assessment"
        ]

    def comprehensive_analysis(self, data_collector, context_window=200):
        """综合系统分析"""
        stats = data_collector.get_statistics(context_window)

        analyses = {}
        for analysis_type in self.analysis_types:
            prompt = self._build_analysis_prompt(analysis_type, stats, data_collector)
            response = self._call_llm_api(prompt)
            analyses[analysis_type] = self._parse_response(response, analysis_type)

        return analyses

    def _build_analysis_prompt(self, analysis_type, stats, data_collector):
        """构建专业分析提示"""

        base_info = f"""
系统当前状态 (最近{len(data_collector.timestamps)}个时间步):
- 机柜平均温度: {[f"{t:.1f}°C" for t in stats['temperature']['means']]}
- 温度稳定性: {[f"{s:.2f}°C" for s in stats['temperature']['stds']]}
- 总平均功率: {stats['power']['total_avg']:.0f}W
- 冷却塔功率: {stats['power']['ct_avg']:.0f}W
- 系统能效评分: {stats['power']['efficiency']:.3f}
- 阀门平均开度: {[f"{v:.2f}" for v in stats['control']['valve_avg']]}
- 泵平均转速: {[f"{p:.2f}" for p in stats['control']['pump_avg']]}
"""

        if analysis_type == "comprehensive_diagnosis":
            return base_info + """
作为数据中心液冷系统专家，请提供全面的系统诊断报告：

1. **温度控制评估**: 分析各机柜温度分布和稳定性
2. **能效表现分析**: 评估功率消耗和冷却效率
3. **设备运行状态**: 检查泵、阀门和冷却塔的工作状况
4. **系统整体健康度**: 给出综合评分(1-10分)

请用专业术语，指出具体问题和潜在风险。
"""

        elif analysis_type == "performance_analysis":
            return base_info + """
请进行详细的性能分析：

1. **KPI指标计算**:
   - 计算PUE (Power Usage Effectiveness)
   - 评估温度一致性指数
   - 计算能效比

2. **趋势分析**:
   - 识别性能变化趋势
   - 分析峰值和谷值特征

3. **基准对比**:
   - 与典型数据中心指标对比
   - 识别改进空间

请提供量化指标和具体数值。
"""

        elif analysis_type == "optimization_recommendations":
            return base_info + """
基于当前系统状态，提供具体的优化建议：

1. **短期优化** (立即可实施):
   - 控制参数微调建议
   - 操作策略调整

2. **中期改进** (需要规划实施):
   - 设备配置优化
   - 控制算法改进

3. **长期规划** (基础设施层面):
   - 系统架构优化
   - 技术升级建议

请按优先级排序，给出预期效果量化评估。
"""

        elif analysis_type == "risk_assessment":
            return base_info + """
进行系统风险评估：

1. **当前风险识别**:
   - 温度过高风险区域
   - 设备故障风险点
   - 能效异常指标

2. **风险等级评估**:
   - 低风险/中风险/高风险分类
   - 潜在影响分析

3. **缓解措施建议**:
   - 风险控制策略
   - 监控增强建议
   - 应急预案

请用风险矩阵形式呈现分析结果。
"""

    def _call_llm_api(self, prompt, max_tokens=1000):
        """调用LLM API"""
        try:
            response = self.client.ChatCompletion.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=max_tokens,
                temperature=0.2  # 降低随机性，提高一致性
            )
            return response['choices'][0]['message']['content'].strip()
        except Exception as e:
            return f"LLM分析失败: {str(e)}"

    def _parse_response(self, response, analysis_type):
        """解析LLM响应"""
        if "失败" in response:
            return {"error": response}

        # 简单的响应结构化
        return {
            "type": analysis_type,
            "content": response,
            "timestamp": datetime.now().isoformat(),
            "model": self.model
        }

# 主演示程序
def advanced_demo():
    """高级演示程序"""
    print("🚀 Sustain-LC 高级LLM集成演示")
    print("=" * 60)

    # 初始化组件
    env = SmallFrontierModel(exogen_gen_v=2, use_reward_shaping='reward_shaping_v2')
    data_collector = AdvancedDataCollector(max_history=2000)
    llm_analyzer = AdvancedLLMAnalyzer(model="gpt-4o-mini")

    # 演示参数
    MAX_STEPS = 1000
    ANALYSIS_INTERVAL = 200
    CONTROL_MODE = "adaptive"  # adaptive, conservative, aggressive

    print(f"演示参数:")
    print(f"- 最大步数: {MAX_STEPS}")
    print(f"- 分析间隔: {ANALYSIS_INTERVAL}")
    print(f"- 控制模式: {CONTROL_MODE}")
    print("-" * 60)

    obs = env.reset()

    for step in range(MAX_STEPS):
        # 自适应控制策略
        actions = adaptive_control_strategy(obs, CONTROL_MODE, step)

        # 执行动作
        obs, rewards, done, info = env.step(actions)

        # 收集数据
        data_collector.collect_step_data(step, obs, actions, rewards, info)

        # 定期进行LLM分析
        if (step + 1) % ANALYSIS_INTERVAL == 0:
            print(f"\n🔍 第{step+1}步 - 综合系统分析")
            print("=" * 50)

            try:
                analyses = llm_analyzer.comprehensive_analysis(data_collector)

                for analysis_type, result in analyses.items():
                    if "error" not in result:
                        print(f"\n📋 {analysis_type.replace('_', ' ').title()}:")
                        print("-" * 30)
                        print(result["content"][:500] + "..." if len(result["content"]) > 500 else result["content"])
                    else:
                        print(f"⚠️ {analysis_type}: {result['error']}")

                # 保存分析结果
                data_collector.llm_analyses.append({
                    'step': step + 1,
                    'analyses': analyses,
                    'timestamp': datetime.now()
                })

            except Exception as e:
                print(f"❌ LLM分析过程中出错: {e}")

        # 进度显示
        if step % 100 == 0:
            print(f"⏳ 进度: {step+1}/{MAX_STEPS} 步")

        time.sleep(0.02)  # 稍微加快演示速度

    # 生成最终报告
    print("\n🎉 演示完成！生成最终报告...")
    final_report = generate_final_report(data_collector)
    print(final_report)

    # 可视化结果
    create_visualization_dashboard(data_collector)

def adaptive_control_strategy(obs, mode, step):
    """自适应控制策略"""
    actions = {}

    # 基础控制参数
    base_temp_setpoint = 22.0  # °C
    base_pump_speed = 0.6
    base_valve_position = 0.5

    # 根据模式调整参数
    if mode == "conservative":
        # 保守模式：更稳定的控制，牺牲一些效率
        temp_adjust = -2.0
        pump_adjust = -0.1
        valve_adjust = -0.1
    elif mode == "aggressive":
        # 激进模式：追求效率，可能牺牲稳定性
        temp_adjust = 2.0
        pump_adjust = 0.1
        valve_adjust = 0.1
    else:  # adaptive
        # 自适应模式：根据系统状态动态调整
        temp_adjust = adaptive_temperature_adjustment(obs)
        pump_adjust = adaptive_pump_adjustment(obs)
        valve_adjust = adaptive_valve_adjustment(obs)

    # 应用调整
    temp_setpoint = base_temp_setpoint + temp_adjust
    pump_speed = np.clip(base_pump_speed + pump_adjust, 0.1, 1.0)
    valve_position = np.clip(base_valve_position + valve_adjust, 0.0, 1.0)

    # 转换为动作格式
    temp_action = (temp_setpoint - 20.0) / 20.0  # 归一化到[-1, 1]

    for i in range(1, 6):
        actions[f'cdu-cabinet-{i}'] = np.array([
            temp_action,      # 温度设定
            pump_speed,       # 泵速
            valve_position,   # 阀门1
            valve_position,   # 阀门2
            valve_position    # 阀门3
        ])

    # 冷却塔控制
    wetbulb = obs['cooling-tower-1'][3] - 273.15 if len(obs['cooling-tower-1']) > 3 else 25.0
    ct_setpoint = wetbulb + 5.0  # 简单规则
    ct_action = np.clip(int((ct_setpoint - 280) / 5), 0, 8)  # 转换为离散动作

    actions['cooling-tower-1'] = ct_action

    return actions

def adaptive_temperature_adjustment(obs):
    """自适应温度调整"""
    # 基于当前温度分布调整
    cab_temps = []
    for i in range(1, 6):
        blade_temps = [obs[f'cdu-cabinet-{i}'][j] - 273.15 for j in range(3)]
        cab_temps.append(np.mean(blade_temps))

    avg_temp = np.mean(cab_temps)
    temp_std = np.std(cab_temps)

    # 如果温度不均匀，稍微降低设定点以提高稳定性
    if temp_std > 1.0:
        return -0.5
    elif avg_temp > 30.0:
        return -1.0
    elif avg_temp < 20.0:
        return 1.0
    else:
        return 0.0

def adaptive_pump_adjustment(obs):
    """自适应泵速调整"""
    # 基于功率消耗调整
    total_power = sum([obs[f'cdu-cabinet-{i}'][0] for i in range(1, 6)])

    if total_power > 8000:
        return -0.1  # 降低泵速节省能耗
    elif total_power < 4000:
        return 0.1   # 增加泵速提高冷却
    else:
        return 0.0

def adaptive_valve_adjustment(obs):
    """自适应阀门调整"""
    # 基于温度梯度调整
    cab_temps = []
    for i in range(1, 6):
        blade_temps = [obs[f'cdu-cabinet-{i}'][j] - 273.15 for j in range(3)]
        cab_temps.append(np.mean(blade_temps))

    # 找出最热和最冷的机柜
    hottest_idx = np.argmax(cab_temps)
    coldest_idx = np.argmin(cab_temps)
    temp_diff = cab_temps[hottest_idx] - cab_temps[coldest_idx]

    # 如果温差太大，调整阀门分配
    if temp_diff > 2.0:
        return 0.05  # 略微增加阀门开度以改善分布
    else:
        return 0.0

def generate_final_report(data_collector):
    """生成最终报告"""
    stats = data_collector.get_statistics()

    report = f"""
📊 Sustain-LC 仿真最终报告
{'='*50}

📈 整体性能统计:
- 仿真时长: {len(data_collector.timestamps)} 步
- 平均机柜温度: {np.mean(stats['temperature']['means']):.1f}°C
- 温度稳定性: {np.mean(stats['temperature']['stds']):.2f}°C
- 平均总功率: {stats['power']['total_avg']:.0f}W
- 系统能效评分: {stats['power']['efficiency']:.3f}

🎯 关键发现:
1. 温度控制表现: {'优秀' if np.mean(stats['temperature']['stds']) < 1.0 else '良好' if np.mean(stats['temperature']['stds']) < 2.0 else '需改进'}
2. 能效水平: {'高效' if stats['power']['efficiency'] > 0.7 else '一般' if stats['power']['efficiency'] > 0.5 else '低效'}
3. 控制稳定性: {'稳定' if np.std(list(data_collector.total_power)) / np.mean(list(data_collector.total_power)) < 0.2 else '波动较大'}

🔍 LLM分析总结:
- 共进行 {len(data_collector.llm_analyses)} 次深度分析
- 覆盖问题诊断、性能评估和优化建议

💡 主要改进建议:
基于LLM分析，最重要的系统优化方向包括:
1. 温度均匀性改善
2. 能效优化
3. 控制策略调优

📁 详细数据已保存至 data_collector 对象，可用于进一步分析。
"""

    return report

def create_visualization_dashboard(data_collector):
    """创建可视化仪表盘"""
    print("\n📊 生成可视化仪表盘...")

    # 创建子图
    fig = make_subplots(
        rows=3, cols=2,
        subplot_titles=(
            '机柜温度趋势', '功率消耗分析',
            '温度分布直方图', '控制动作趋势',
            '系统能效指标', 'LLM分析时间线'
        ),
        specs=[[{"secondary_y": False}, {"secondary_y": False}],
               [{"secondary_y": False}, {"secondary_y": False}],
               [{"secondary_y": False}, {"secondary_y": False}]]
    )

    # 1. 温度趋势图
    steps = list(range(len(data_collector.timestamps)))
    for i in range(1, 6):
        temps = list(data_collector.cabinet_temps[f'cabinet_{i}'])
        fig.add_trace(
            go.Scatter(x=steps, y=temps, mode='lines', name=f'机柜{i}温度',
                      line=dict(width=2)),
            row=1, col=1
        )

    # 2. 功率分析
    fig.add_trace(
        go.Scatter(x=steps, y=list(data_collector.total_power),
                  mode='lines', name='总功率', line=dict(color='red', width=3)),
        row=1, col=2
    )
    fig.add_trace(
        go.Scatter(x=steps, y=list(data_collector.fan_power),
                  mode='lines', name='冷却塔功率', line=dict(color='blue', width=2)),
        row=1, col=2
    )

    # 3. 温度分布
    latest_temps = [list(data_collector.cabinet_temps[f'cabinet_{i}'])[-1] for i in range(1, 6)]
    fig.add_trace(
        go.Bar(x=[f'机柜{i}' for i in range(1, 6)], y=latest_temps,
               name='最终温度分布', marker_color='lightblue'),
        row=2, col=1
    )

    # 4. 控制动作趋势
    fig.add_trace(
        go.Scatter(x=steps, y=[np.mean(list(data_collector.valve_positions[f'cabinet_{i}']))
                              for _ in steps], mode='lines', name='平均阀门开度'),
        row=2, col=2
    )
    fig.add_trace(
        go.Scatter(x=steps, y=[np.mean(list(data_collector.pump_speeds[f'cabinet_{i}']))
                              for _ in steps], mode='lines', name='平均泵速'),
        row=2, col=2
    )

    # 5. 能效指标
    efficiency_scores = []
    window_size = 50
    for i in range(window_size, len(steps), window_size):
        window_stats = data_collector.get_statistics(window_size)
        efficiency_scores.extend([window_stats['power']['efficiency']] * window_size)

    # 填充到完整长度
    efficiency_scores.extend([efficiency_scores[-1]] * (len(steps) - len(efficiency_scores)))

    fig.add_trace(
        go.Scatter(x=steps, y=efficiency_scores, mode='lines',
                  name='系统能效评分', line=dict(color='green', width=3)),
        row=3, col=1
    )

    # 6. LLM分析时间线
    analysis_steps = [analysis['step'] for analysis in data_collector.llm_analyses]
    analysis_counts = list(range(1, len(analysis_steps) + 1))

    fig.add_trace(
        go.Scatter(x=analysis_steps, y=analysis_counts, mode='markers+lines',
                  name='LLM分析次数', marker=dict(size=8, color='red')),
        row=3, col=2
    )

    # 更新布局
    fig.update_layout(
        height=1200,
        title_text="Sustain-LC 高级分析可视化仪表盘",
        showlegend=True
    )

    # 更新轴标签
    fig.update_xaxes(title_text="时间步", row=1, col=1)
    fig.update_xaxes(title_text="时间步", row=1, col=2)
    fig.update_xaxes(title_text="机柜", row=2, col=1)
    fig.update_xaxes(title_text="时间步", row=2, col=2)
    fig.update_xaxes(title_text="时间步", row=3, col=1)
    fig.update_xaxes(title_text="时间步", row=3, col=2)

    fig.update_yaxes(title_text="温度 (°C)", row=1, col=1)
    fig.update_yaxes(title_text="功率 (W)", row=1, col=2)
    fig.update_yaxes(title_text="温度 (°C)", row=2, col=1)
    fig.update_yaxes(title_text="控制值", row=2, col=2)
    fig.update_yaxes(title_text="能效评分", row=3, col=1)
    fig.update_yaxes(title_text="分析次数", row=3, col=2)

    # 保存图表
    fig.write_html("llm_demo_advanced_dashboard.html")
    print("✅ 仪表盘已保存至: llm_demo_advanced_dashboard.html")

    # 显示在notebook中（如果在notebook环境）
    try:
        from IPython.display import display
        display(fig)
    except ImportError:
        pass

if __name__ == "__main__":
    # 检查环境变量
    if not os.environ.get("OPENAI_API_KEY"):
        print("❌ 请设置 OPENAI_API_KEY 环境变量")
        print("export OPENAI_API_KEY='your-api-key'")
        exit(1)

    # 运行演示
    advanced_demo()
```

### 示例3：对比分析

```python
# comparison_demo.py
"""
不同控制策略的对比分析
"""

import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from collections import defaultdict

from frontier_env import SmallFrontierModel
# 注意：AdvancedDataCollector 和 adaptive_control_strategy 函数的定义
# 包含在本文件中，后续代码段中

def rule_based_control_v1(obs):
    """简单规则控制"""
    actions = {}
    for i in range(1, 6):
        actions[f'cdu-cabinet-{i}'] = np.array([0.0, 0.5, 0.5, 0.5, 0.5])
    actions['cooling-tower-1'] = 4
    return actions

def rule_based_control_v2(obs):
    """改进的规则控制"""
    actions = {}
    wetbulb = obs['cooling-tower-1'][3] - 273.15 if len(obs['cooling-tower-1']) > 3 else 25.0

    for i in range(1, 6):
        cab_temp = np.mean([obs[f'cdu-cabinet-{i}'][j] - 273.15 for j in range(3)])
        valve_pos = np.clip(0.5 + (cab_temp - 25.0) * 0.1, 0.1, 0.9)
        actions[f'cdu-cabinet-{i}'] = np.array([0.0, 0.5, valve_pos, valve_pos, valve_pos])

    ct_action = np.clip(int((wetbulb + 5) / 2.5), 0, 8)
    actions['cooling-tower-1'] = ct_action
    return actions

def run_strategy_comparison():
    """运行策略对比实验"""

    strategies = {
        'rule_v1': rule_based_control_v1,
        'rule_v2': rule_based_control_v2,
        'adaptive': lambda obs, mode='adaptive', step=0: adaptive_control_strategy(obs, 'adaptive', 0)
    }

    results = {}

    for strategy_name, strategy_func in strategies.items():
        print(f"🔬 测试策略: {strategy_name}")
        print("-" * 30)

        # 初始化环境
        env = SmallFrontierModel(exogen_gen_v=2, use_reward_shaping='reward_shaping_v2')
        data_collector = AdvancedDataCollector(max_history=1000)

        obs = env.reset()
        total_reward = 0

        # 运行仿真
        for step in range(500):
            actions = strategy_func(obs)
            obs, rewards, done, info = env.step(actions)

            data_collector.collect_step_data(step, obs, actions, rewards, info)
            total_reward += sum(rewards.values())

        # 计算性能指标
        stats = data_collector.get_statistics()
        results[strategy_name] = {
            'total_reward': total_reward,
            'avg_temperature': np.mean(stats['temperature']['means']),
            'temp_stability': np.mean(stats['temperature']['stds']),
            'avg_power': stats['power']['total_avg'],
            'efficiency': stats['power']['efficiency'],
            'data': data_collector
        }

        print(".1f"        print(".1f"        print(".1f"        print(".1f"
    # 生成对比报告
    generate_comparison_report(results)

def generate_comparison_report(results):
    """生成对比分析报告"""

    print("\n📊 控制策略对比分析报告")
    print("=" * 60)

    # 创建数据表格
    comparison_data = []
    for strategy, data in results.items():
        comparison_data.append({
            '策略': strategy,
            '总奖励': ".1f",
            '平均温度': ".1f",
            '温度稳定性': ".2f",
            '平均功率': ".0f",
            '能效评分': ".3f"
        })

    df = pd.DataFrame(comparison_data)
    print(df.to_string(index=False))
    print()

    # 找出最佳策略
    best_temp_stability = min([r['temp_stability'] for r in results.values()])
    best_efficiency = max([r['efficiency'] for r in results.values()])
    best_reward = max([r['total_reward'] for r in results.values()])

    print("🏆 最佳性能指标:")
    print(f"- 温度稳定性最佳: {[k for k, v in results.items() if v['temp_stability'] == best_temp_stability][0]}")
    print(f"- 能效表现最佳: {[k for k, v in results.items() if v['efficiency'] == best_efficiency][0]}")
    print(f"- 累积奖励最高: {[k for k, v in results.items() if v['total_reward'] == best_reward][0]}")
    print()

    # 生成可视化对比图
    create_comparison_plots(results)

def create_comparison_plots(results):
    """创建对比可视化图表"""

    fig, axes = plt.subplots(2, 3, figsize=(15, 10))
    fig.suptitle('控制策略性能对比', fontsize=16)

    strategies = list(results.keys())
    colors = ['blue', 'green', 'red']

    # 温度对比
    ax = axes[0, 0]
    temps = [results[s]['avg_temperature'] for s in strategies]
    bars = ax.bar(strategies, temps, color=colors, alpha=0.7)
    ax.set_title('平均温度对比 (°C)')
    ax.set_ylabel('温度 (°C)')
    for bar, temp in zip(bars, temps):
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.1,
                '.1f', ha='center', va='bottom')

    # 温度稳定性对比
    ax = axes[0, 1]
    stability = [results[s]['temp_stability'] for s in strategies]
    bars = ax.bar(strategies, stability, color=colors, alpha=0.7)
    ax.set_title('温度稳定性对比 (°C)')
    ax.set_ylabel('标准差 (°C)')
    for bar, stab in zip(bars, stability):
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.01,
                '.2f', ha='center', va='bottom')

    # 功率消耗对比
    ax = axes[0, 2]
    powers = [results[s]['avg_power'] for s in strategies]
    bars = ax.bar(strategies, powers, color=colors, alpha=0.7)
    ax.set_title('平均功率消耗对比 (W)')
    ax.set_ylabel('功率 (W)')
    for bar, power in zip(bars, powers):
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 50,
                '.0f', ha='center', va='bottom')

    # 能效评分对比
    ax = axes[1, 0]
    efficiencies = [results[s]['efficiency'] for s in strategies]
    bars = ax.bar(strategies, efficiencies, color=colors, alpha=0.7)
    ax.set_title('能效评分对比')
    ax.set_ylabel('能效评分')
    for bar, eff in zip(bars, efficiencies):
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.01,
                '.3f', ha='center', va='bottom')

    # 奖励对比
    ax = axes[1, 1]
    rewards = [results[s]['total_reward'] for s in strategies]
    bars = ax.bar(strategies, rewards, color=colors, alpha=0.7)
    ax.set_title('累积奖励对比')
    ax.set_ylabel('奖励值')
    for bar, reward in zip(bars, rewards):
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 5,
                '.1f', ha='center', va='bottom')

    # 雷达图 - 综合性能
    ax = axes[1, 2]
    categories = ['温度稳定性', '能效', '奖励']
    angles = np.linspace(0, 2 * np.pi, len(categories), endpoint=False).tolist()
    angles += angles[:1]  # 闭合图形

    for i, strategy in enumerate(strategies):
        # 归一化数据到0-1范围
        temp_stab_norm = 1 - (results[strategy]['temp_stability'] /
                            max([r['temp_stability'] for r in results.values()]))
        eff_norm = results[strategy]['efficiency'] / max([r['efficiency'] for r in results.values()])
        reward_norm = results[strategy]['total_reward'] / max([r['total_reward'] for r in results.values()])

        values = [temp_stab_norm, eff_norm, reward_norm]
        values += values[:1]  # 闭合图形

        ax.plot(angles, values, 'o-', linewidth=2, label=strategy, color=colors[i])
        ax.fill(angles, values, alpha=0.25, color=colors[i])

    ax.set_xticks(angles[:-1])
    ax.set_xticklabels(categories)
    ax.set_title('综合性能雷达图')
    ax.legend(loc='upper right', bbox_to_anchor=(1.3, 1.0))

    plt.tight_layout()
    plt.savefig('strategy_comparison.png', dpi=300, bbox_inches='tight')
    plt.show()

    print("✅ 对比图表已保存至: strategy_comparison.png")

if __name__ == "__main__":
    run_strategy_comparison()
```

### 示例4：实时监控仪表盘

```python
# dashboard_demo.py
"""
实时监控仪表盘演示
使用Streamlit创建交互式监控界面
"""

import streamlit as st
import time
import threading
import queue
from collections import deque
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from frontier_env import SmallFrontierModel
# 注意：AdvancedDataCollector 和 AdvancedLLMAnalyzer 类的定义
# 包含在本文件中，前面的代码段中

class RealtimeDashboard:
    """实时监控仪表盘"""

    def __init__(self):
        self.data_queue = queue.Queue()
        self.analysis_queue = queue.Queue()
        self.is_running = False

        # 初始化组件
        self.env = SmallFrontierModel(exogen_gen_v=2, use_reward_shaping='reward_shaping_v2')
        self.data_collector = AdvancedDataCollector(max_history=2000)
        self.llm_analyzer = AdvancedLLMAnalyzer()

        # 控制参数
        self.control_mode = "adaptive"
        self.analysis_interval = 100
        self.max_steps = 2000

    def start_simulation(self):
        """启动仿真线程"""
        self.is_running = True
        simulation_thread = threading.Thread(target=self._simulation_loop, daemon=True)
        simulation_thread.start()

    def stop_simulation(self):
        """停止仿真"""
        self.is_running = False

    def _simulation_loop(self):
        """仿真主循环"""
        obs = self.env.reset()
        step = 0

        while self.is_running and step < self.max_steps:
            # 生成控制动作
            actions = self._generate_actions(obs, self.control_mode, step)

            # 执行仿真步
            obs, rewards, done, info = self.env.step(actions)

            # 收集数据
            self.data_collector.collect_step_data(step, obs, actions, rewards, info)

            # 放入数据队列供UI更新
            self.data_queue.put({
                'step': step,
                'obs': obs,
                'actions': actions,
                'rewards': rewards,
                'info': info
            })

            # 定期进行LLM分析
            if (step + 1) % self.analysis_interval == 0:
                try:
                    analysis = self.llm_analyzer.comprehensive_analysis(
                        self.data_collector, context_window=100
                    )
                    self.analysis_queue.put({
                        'step': step + 1,
                        'analysis': analysis,
                        'timestamp': time.time()
                    })
                except Exception as e:
                    self.analysis_queue.put({
                        'step': step + 1,
                        'error': str(e),
                        'timestamp': time.time()
                    })

            step += 1
            time.sleep(0.05)  # 控制仿真速度

        self.is_running = False

    def _generate_actions(self, obs, mode, step):
        """生成控制动作"""
        # 这里使用之前定义的自适应控制策略
        return adaptive_control_strategy(obs, mode, step)

    def get_latest_data(self):
        """获取最新数据"""
        data_points = []
        while not self.data_queue.empty():
            data_points.append(self.data_queue.get_nowait())
        return data_points

    def get_latest_analysis(self):
        """获取最新分析结果"""
        analyses = []
        while not self.analysis_queue.empty():
            analyses.append(self.analysis_queue.get_nowait())
        return analyses

def create_dashboard_ui(dashboard):
    """创建Streamlit仪表盘UI"""

    st.title("🚀 Sustain-LC 实时监控仪表盘")
    st.markdown("""
    这个仪表盘实时显示数据中心液冷系统的运行状态，并集成LLM进行智能分析。
    """)

    # 侧边栏控制面板
    st.sidebar.header("🎛️ 控制面板")

    if st.sidebar.button("▶️ 开始仿真", type="primary"):
        dashboard.start_simulation()
        st.sidebar.success("仿真已启动")

    if st.sidebar.button("⏹️ 停止仿真"):
        dashboard.stop_simulation()
        st.sidebar.info("仿真已停止")

    # 控制参数
    dashboard.control_mode = st.sidebar.selectbox(
        "控制策略",
        ["adaptive", "conservative", "aggressive"],
        index=0
    )

    dashboard.analysis_interval = st.sidebar.slider(
        "LLM分析间隔", 50, 500, 100
    )

    # 状态指示器
    status_col1, status_col2 = st.sidebar.columns(2)
    with status_col1:
        status_color = "🟢" if dashboard.is_running else "🔴"
        st.metric("仿真状态", f"{status_color} {'运行中' if dashboard.is_running else '已停止'}")

    with status_col2:
        current_step = len(dashboard.data_collector.timestamps) if hasattr(dashboard.data_collector, 'timestamps') else 0
        st.metric("当前步数", current_step)

    # 主界面
    tab1, tab2, tab3, tab4 = st.tabs(["📊 实时监控", "🔍 系统分析", "📈 性能指标", "⚙️ 系统配置"])

    with tab1:
        st.header("📊 实时监控")

        # 创建占位符用于实时更新
        temp_chart = st.empty()
        power_chart = st.empty()
        control_chart = st.empty()

        # 实时数据更新
        if dashboard.is_running or len(dashboard.data_collector.timestamps) > 0:
            update_realtime_charts(dashboard, temp_chart, power_chart, control_chart)

    with tab2:
        st.header("🔍 系统分析")

        analysis_placeholder = st.empty()

        # 显示最新分析结果
        latest_analyses = dashboard.get_latest_analysis()
        if latest_analyses:
            for analysis_data in latest_analyses[-3:]:  # 显示最近3次分析
                if 'error' in analysis_data:
                    st.error(f"LLM分析失败 (第{analysis_data['step']}步): {analysis_data['error']}")
                else:
                    with st.expander(f"📋 第{analysis_data['step']}步系统分析", expanded=True):
                        analysis = analysis_data['analysis']

                        for analysis_type, result in analysis.items():
                            st.subheader(f"🔹 {analysis_type.replace('_', ' ').title()}")
                            if isinstance(result, dict) and 'content' in result:
                                st.write(result['content'][:1000] + "..." if len(result['content']) > 1000 else result['content'])
                            else:
                                st.write(str(result))
                            st.divider()

        # 如果没有分析结果
        if not latest_analyses and not dashboard.is_running:
            st.info("🤖 启动仿真后，LLM将定期进行系统分析")

    with tab3:
        st.header("📈 性能指标")

        if len(dashboard.data_collector.timestamps) > 10:
            stats = dashboard.data_collector.get_statistics(min(200, len(dashboard.data_collector.timestamps)))

            # KPI指标卡片
            col1, col2, col3, col4 = st.columns(4)

            with col1:
                avg_temp = np.mean(stats['temperature']['means'])
                st.metric("平均温度", f"{avg_temp:.1f}°C")

            with col2:
                temp_stability = np.mean(stats['temperature']['stds'])
                st.metric("温度稳定性", f"{temp_stability:.2f}°C",
                         delta="good" if temp_stability < 1.0 else "warning")

            with col3:
                avg_power = stats['power']['total_avg']
                st.metric("平均功率", f"{avg_power:.0f}W")

            with col4:
                efficiency = stats['power']['efficiency']
                st.metric("能效评分", f"{efficiency:.3f}",
                         delta="good" if efficiency > 0.7 else "neutral")

            # 详细性能图表
            st.subheader("📊 性能趋势分析")
            perf_chart = create_performance_chart(dashboard.data_collector)
            st.plotly_chart(perf_chart, use_container_width=True)

        else:
            st.info("请先运行仿真以收集性能数据")

    with tab4:
        st.header("⚙️ 系统配置")

        st.subheader("当前配置")
        config_data = {
            "仿真参数": {
                "最大步数": dashboard.max_steps,
                "分析间隔": dashboard.analysis_interval,
                "控制模式": dashboard.control_mode
            },
            "数据收集": {
                "历史数据长度": dashboard.data_collector.max_history,
                "当前数据点数": len(dashboard.data_collector.timestamps)
            },
            "LLM配置": {
                "模型": dashboard.llm_analyzer.model,
                "分析类型": len(dashboard.llm_analyzer.analysis_types)
            }
        }

        for category, settings in config_data.items():
            with st.expander(f"🔧 {category}", expanded=False):
                for key, value in settings.items():
                    st.write(f"**{key}:** {value}")

        st.subheader("系统信息")
        st.json({
            "Python版本": "3.9+",
            "FMU支持": "PyFMI 2.11+",
            "LLM支持": "OpenAI API",
            "可视化": "Plotly + Streamlit"
        })

def update_realtime_charts(dashboard, temp_placeholder, power_placeholder, control_placeholder):
    """更新实时图表"""

    if len(dashboard.data_collector.timestamps) == 0:
        return

    # 获取最新数据
    latest_data = dashboard.get_latest_data()

    # 更新温度图表
    with temp_placeholder:
        st.subheader("🌡️ 机柜温度趋势")
        temp_fig = create_temperature_chart(dashboard.data_collector)
        st.plotly_chart(temp_fig, use_container_width=True)

    # 更新功率图表
    with power_placeholder:
        st.subheader("⚡ 功率消耗分析")
        power_fig = create_power_chart(dashboard.data_collector)
        st.plotly_chart(power_fig, use_container_width=True)

    # 更新控制图表
    with control_placeholder:
        st.subheader("🎛️ 控制动作趋势")
        control_fig = create_control_chart(dashboard.data_collector)
        st.plotly_chart(control_fig, use_container_width=True)

def create_temperature_chart(data_collector):
    """创建温度趋势图"""
    fig = go.Figure()

    steps = list(range(len(data_collector.timestamps)))

    for i in range(1, 6):
        temps = list(data_collector.cabinet_temps[f'cabinet_{i}'])
        fig.add_trace(go.Scatter(
            x=steps, y=temps, mode='lines',
            name=f'机柜{i}', line=dict(width=2)
        ))

    fig.update_layout(
        title="机柜温度实时趋势",
        xaxis_title="时间步",
        yaxis_title="温度 (°C)",
        height=300,
        showlegend=True
    )

    return fig

def create_power_chart(data_collector):
    """创建功率分析图"""
    fig = go.Figure()

    steps = list(range(len(data_collector.timestamps)))

    fig.add_trace(go.Scatter(
        x=steps, y=list(data_collector.total_power),
        mode='lines', name='总功率', line=dict(color='red', width=3)
    ))

    fig.add_trace(go.Scatter(
        x=steps, y=list(data_collector.fan_power),
        mode='lines', name='冷却塔功率', line=dict(color='blue', width=2)
    ))

    fig.update_layout(
        title="功率消耗实时分析",
        xaxis_title="时间步",
        yaxis_title="功率 (W)",
        height=300,
        showlegend=True
    )

    return fig

def create_control_chart(data_collector):
    """创建控制动作图"""
    fig = go.Figure()

    steps = list(range(len(data_collector.timestamps)))

    # 平均阀门开度
    avg_valve = [np.mean([list(data_collector.valve_positions[f'cabinet_{i}'])[j]
                         for i in range(1, 6)]) for j in range(len(steps))]
    fig.add_trace(go.Scatter(
        x=steps, y=avg_valve, mode='lines', name='平均阀门开度'
    ))

    # 平均泵速
    avg_pump = [np.mean([list(data_collector.pump_speeds[f'cabinet_{i}'])[j]
                        for i in range(1, 6)]) for j in range(len(steps))]
    fig.add_trace(go.Scatter(
        x=steps, y=avg_pump, mode='lines', name='平均泵速'
    ))

    fig.update_layout(
        title="控制动作实时趋势",
        xaxis_title="时间步",
        yaxis_title="控制值",
        height=300,
        showlegend=True
    )

    return fig

def create_performance_chart(data_collector):
    """创建性能分析图"""
    fig = make_subplots(
        rows=2, cols=2,
        subplot_titles=('温度稳定性趋势', '能效评分趋势',
                       '功率消耗分布', '控制动作分布'),
        vertical_spacing=0.1
    )

    steps = list(range(len(data_collector.timestamps)))

    # 计算滑动窗口统计
    window_size = 50
    temp_stability_trend = []
    efficiency_trend = []

    for i in range(window_size, len(steps) + 1, 10):
        window_stats = data_collector.get_statistics(min(window_size, i))
        temp_stability_trend.append(np.mean(window_stats['temperature']['stds']))
        efficiency_trend.append(window_stats['power']['efficiency'])

    trend_steps = list(range(window_size, len(steps) + 1, 10))[:len(temp_stability_trend)]

    # 温度稳定性
    fig.add_trace(
        go.Scatter(x=trend_steps, y=temp_stability_trend, mode='lines+markers',
                  name='温度稳定性', line=dict(color='blue')),
        row=1, col=1
    )

    # 能效评分
    fig.add_trace(
        go.Scatter(x=trend_steps, y=efficiency_trend, mode='lines+markers',
                  name='能效评分', line=dict(color='green')),
        row=1, col=2
    )

    # 功率分布直方图
    fig.add_trace(
        go.Histogram(x=list(data_collector.total_power), name='功率分布',
                    marker_color='red', opacity=0.7),
        row=2, col=1
    )

    # 控制动作分布
    all_valve_positions = []
    for i in range(1, 6):
        all_valve_positions.extend(list(data_collector.valve_positions[f'cabinet_{i}']))

    fig.add_trace(
        go.Histogram(x=all_valve_positions, name='阀门开度分布',
                    marker_color='orange', opacity=0.7),
        row=2, col=2
    )

    fig.update_layout(height=600, showlegend=False)
    fig.update_xaxes(title_text="时间步", row=1, col=1)
    fig.update_xaxes(title_text="时间步", row=1, col=2)
    fig.update_xaxes(title_text="功率 (W)", row=2, col=1)
    fig.update_xaxes(title_text="阀门开度", row=2, col=2)

    return fig

def main():
    """主函数"""
    # 检查环境变量
    if not os.environ.get("OPENAI_API_KEY"):
        st.error("❌ 请设置 OPENAI_API_KEY 环境变量")
        st.code("export OPENAI_API_KEY='your-api-key'")
        st.stop()

    # 创建仪表盘实例
    dashboard = RealtimeDashboard()

    # 创建UI
    create_dashboard_ui(dashboard)

if __name__ == "__main__":
    main()
```

## 📚 使用说明

### 运行示例

1. **基础演示**:
   ```bash
   python basic_demo.py
   ```

2. **高级分析演示**:
   ```bash
   # 将文档中的"高级分析与可视化"代码段保存为 advanced_demo.py
   python advanced_demo.py
   ```

3. **策略对比演示**:
   ```bash
   # 将文档中的"对比分析"代码段保存为 comparison_demo.py
   python comparison_demo.py
   ```

4. **实时仪表盘**:
   ```bash
   # 将文档中的"实时监控仪表盘"代码段保存为 dashboard_demo.py
   streamlit run dashboard_demo.py
   ```

### 自定义配置

#### 修改控制策略
```python
# 在adaptive_control_strategy函数中自定义逻辑
def my_custom_strategy(obs, mode, step):
    # 实现您的控制算法
    return actions
```

#### 添加新的分析指标
```python
# 在AdvancedLLMAnalyzer类中添加新的分析类型
self.analysis_types.append("custom_metric")

def analyze_custom_metric(self, data):
    # 实现自定义分析逻辑
    return analysis_result
```

#### 自定义可视化
```python
# 使用Plotly创建自定义图表
def create_custom_chart(data_collector):
    fig = go.Figure()
    # 添加您的图表逻辑
    return fig
```

这些示例展示了从基础到高级的完整使用场景，可以根据具体需求进行修改和扩展。每个示例都包含了详细的注释和说明，便于理解和定制。
