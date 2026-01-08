# API参考文档

## 🔧 核心类和方法

### QwenClient 类

Qwen LLM API客户端，负责系统状态分析和专家建议生成。

#### 初始化方法

```python
class QwenClient:
    def __init__(self,
                 api_key: Optional[str] = None,
                 base_url: str = "https://dashscope.aliyuncs.com/api/v1/services/aigc/text-generation/generation",
                 model: str = "qwen-turbo",
                 timeout: int = 30,
                 max_retries: int = 3,
                 retry_delay: float = 1.0):
```

**参数**:
- `api_key`: Qwen API密钥，默认从QWEN_API_KEY环境变量读取
- `base_url`: API端点URL
- `model`: 使用的Qwen模型名称
- `timeout`: 请求超时时间(秒)
- `max_retries`: 最大重试次数
- `retry_delay`: 重试间隔时间(秒)

#### 核心方法

##### analyze_system_state(data_collector, context_window=100)

对系统当前状态进行多维度分析。

**参数**:
- `data_collector`: 数据收集器实例
- `context_window`: 分析的历史数据窗口大小

**返回值**:
```python
{
    "temperature_analysis": {
        "summary": "温度控制总体稳定...",
        "issues": ["机柜3温度波动较大"],
        "recommendations": ["调整阀门开度"]
    },
    "efficiency_analysis": {
        "pue": 1.15,
        "power_distribution": {...},
        "optimization_potential": "15%"
    }
}
```

##### generate_recommendations(analyses, current_strategy)

基于分析结果生成行动建议。

**参数**:
- `analyses`: 分析结果字典
- `current_strategy`: 当前使用的控制策略

**返回值**: 包含具体建议的字符串

### DataCollector 类

负责收集和处理仿真过程中的所有数据。

#### 核心方法

##### collect_step_data(step, info, reward, scaled_obs)

收集单步仿真数据。

**参数**:
- `step`: 当前时间步
- `info`: 环境返回的info字典
- `reward`: 奖励值字典
- `scaled_obs`: 归一化后的观察值

##### get_recent_data(window_size=100)

获取最近的数据窗口。

**返回值**: 包含最近数据的字典

### ControlStrategies 类

实现不同的控制策略。

#### 可用策略

##### rl_control(ppo_agent, state_dict)

使用训练好的RL模型进行控制。

##### rule_based_control(step, wetbulb_temp)

基于规则的控制策略。

##### random_control()

随机控制策略，用于基准测试。

### Visualizer 类

负责创建各种可视化图表。

#### 主要方法

##### create_temperature_plot(data_collector)

创建温度趋势图。

**返回值**: Plotly图形对象

##### create_power_plot(data_collector)

创建功率消耗分析图。

##### create_reward_plot(data_collector)

创建奖励趋势图。

### PerformanceMonitor 类

性能监控和指标计算。

#### 监控指标

##### calculate_temperature_stability(temp_data)

计算温度稳定性指标。

**计算公式**:
```
stability = 1.0 / (1.0 + std_deviation)
```

##### calculate_energy_efficiency(power_data, temp_data)

计算综合能效评分。

## 📊 数据格式规范

### 观察空间数据格式

```python
observation = {
    'cdu-cabinet-1': np.array([temp1, temp2, temp3, power1, power2, power3]),
    'cdu-cabinet-2': np.array([temp1, temp2, temp3, power1, power2, power3]),
    # ... 其他机柜
    'cooling-tower-1': np.array([fan_power, water_temp_leaving, wetbulb_temp])
}
```

### 动作空间数据格式

```python
action = {
    'cdu-cabinet-1': np.array([supply_temp, pump_speed, valve1, valve2, valve3]),
    'cdu-cabinet-2': np.array([supply_temp, pump_speed, valve1, valve2, valve3]),
    # ... 其他机柜
    'cooling-tower-1': discrete_action_index  # 0-8之间的整数
}
```

### 奖励数据格式

```python
reward = {
    'CDUCAB': combined_cabinet_reward,  # 5个机柜奖励的组合
    'CT': cooling_tower_reward         # 冷却塔奖励
}
```

### Info字典格式

```python
info = {
    # 原始物理数据
    'cdu-cabinet-1': [temp1, temp2, temp3, power1, power2, power3],
    'cdu-cabinet-2': [...],
    # ...
    'cooling-tower-1': [fan_power, water_temp, wetbulb_temp],

    # 控制动作
    'actions': action_dict,
    'actions_newsetpoint': ct_setpoint_kelvin,

    # 其他元数据
    'timestamp': datetime.now(),
    'step': current_step
}
```

## 🔄 配置参数详解

### 环境配置

```python
ENV_CONFIG = {
    'env_name': 'SmallFrontierModel',
    'reward_version': 2,  # 1, 2
    'exogen_gen_v': 2,    # 1, 2
    'random_seed': 123,
    'step_size': 15.0,   # FMU仿真步长(秒)
    'max_episode_length': 200
}
```

### LLM配置

```python
LLM_CONFIG = {
    'model': 'gpt-4o-mini',
    'max_tokens': 800,
    'temperature': 0.3,
    'analysis_interval': 100,  # 每N步进行一次分析
    'context_window': 50,     # 分析的历史数据窗口
    'cache_enabled': True,    # 启用响应缓存
    'batch_size': 5          # 批量API调用大小
}
```

### 可视化配置

```python
VISUALIZATION_CONFIG = {
    'theme': 'plotly_white',
    'height': 400,
    'width': None,  # 自适应宽度
    'update_interval': 10,  # 图表更新间隔(步)
    'max_points': 1000,    # 图表最大显示点数
    'animation_duration': 500  # 动画持续时间(ms)
}
```

### 性能监控配置

```python
MONITOR_CONFIG = {
    'metrics_update_interval': 10,
    'anomaly_detection': {
        'enabled': True,
        'threshold': 3.0,  # Z-score阈值
        'window_size': 50  # 检测窗口大小
    },
    'alerts': {
        'temperature_threshold': 350.0,  # 温度告警阈值(K)
        'power_threshold': 10000.0       # 功率告警阈值(W)
    }
}
```

## 🚨 错误处理

### 异常类型

#### LLMAnalysisError
LLM分析过程中的异常。

```python
class LLMAnalysisError(Exception):
    """LLM分析相关异常"""
    def __init__(self, message, error_code=None):
        super().__init__(message)
        self.error_code = error_code
```

#### DataCollectionError
数据收集过程中的异常。

```python
class DataCollectionError(Exception):
    """数据收集相关异常"""
    def __init__(self, message, data_type=None):
        super().__init__(message)
        self.data_type = data_type
```

#### EnvironmentError
环境交互过程中的异常。

```python
class EnvironmentError(Exception):
    """环境交互相关异常"""
    def __init__(self, message, env_state=None):
        super().__init__(message)
        self.env_state = env_state
```

### 错误处理策略

```python
def safe_llm_call(func):
    """装饰器：安全的LLM API调用"""
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except openai.error.RateLimitError:
            logger.warning("API速率限制，等待重试")
            time.sleep(60)
            return func(*args, **kwargs)
        except openai.error.APIError as e:
            logger.error(f"OpenAI API错误: {e}")
            return generate_fallback_response()
        except Exception as e:
            logger.error(f"意外错误: {e}")
            return generate_error_response(str(e))
    return wrapper
```

## 📈 性能优化

### 内存优化

#### 数据压缩
```python
class DataCompressor:
    def compress_time_series(self, data, method='rle'):
        """时间序列数据压缩"""
        if method == 'rle':
            return self._run_length_encoding(data)
        elif method == 'delta':
            return self._delta_encoding(data)
        else:
            return data

    def _run_length_encoding(self, data):
        """游程编码压缩"""
        compressed = []
        current_value = data[0]
        count = 1

        for value in data[1:]:
            if value == current_value:
                count += 1
            else:
                compressed.append((current_value, count))
                current_value = value
                count = 1

        compressed.append((current_value, count))
        return compressed
```

#### 缓存机制
```python
class ResponseCache:
    def __init__(self, max_size=100):
        self.cache = {}
        self.max_size = max_size
        self.access_order = []

    def get(self, key):
        if key in self.cache:
            self._update_access_order(key)
            return self.cache[key]
        return None

    def put(self, key, value):
        if len(self.cache) >= self.max_size:
            # LRU淘汰
            oldest_key = self.access_order.pop(0)
            del self.cache[oldest_key]

        self.cache[key] = value
        self._update_access_order(key)
```

### 计算优化

#### 批量处理
```python
def batch_process_analyses(self, data_batch):
    """批量处理多个分析请求"""
    # 合并相似请求
    # 并行API调用
    # 结果后处理
    pass
```

#### 异步处理
```python
async def async_llm_analysis(self, data_collector):
    """异步LLM分析"""
    loop = asyncio.get_event_loop()

    # 在线程池中运行同步API调用
    result = await loop.run_in_executor(
        None, self._sync_llm_call, data_collector
    )

    return result
```

## 🔍 调试和监控

### 日志配置

```python
import logging

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('llm_demo.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger('LLM_Demo')
```

### 性能监控

```python
class PerformanceTracker:
    def __init__(self):
        self.metrics = {
            'api_calls': 0,
            'api_latency': [],
            'memory_usage': [],
            'cpu_usage': []
        }

    def track_api_call(self, latency):
        self.metrics['api_calls'] += 1
        self.metrics['api_latency'].append(latency)

    def get_summary(self):
        return {
            'total_api_calls': self.metrics['api_calls'],
            'avg_latency': np.mean(self.metrics['api_latency']),
            'max_latency': np.max(self.metrics['api_latency']),
            'memory_peak': np.max(self.metrics['memory_usage'])
        }
```

### 健康检查

```python
def health_check():
    """系统健康检查"""
    checks = {
        'environment': check_environment_status(),
        'llm_api': check_llm_api_status(),
        'data_collection': check_data_collection_status(),
        'visualization': check_visualization_status()
    }

    overall_health = all(checks.values())

    return {
        'healthy': overall_health,
        'checks': checks,
        'timestamp': datetime.now().isoformat()
    }
```

## 📚 使用示例

### 基本用法

```python
from llm_analyzer import LLMAnalyzer
from data_collector import DataCollector
from control_strategies import ControlStrategies

# 初始化组件
analyzer = LLMAnalyzer()
data_collector = DataCollector()

# 运行仿真并收集数据
for step in range(1000):
    # 执行控制动作
    action = ControlStrategies.rule_based_control(step)
    obs, reward, done, info = env.step(action)

    # 收集数据
    data_collector.collect_step_data(step, info, reward, obs)

    # 定期进行LLM分析
    if step % 100 == 0:
        analysis = analyzer.analyze_system_state(data_collector)
        print(f"Step {step}: {analysis}")
```

### 高级用法

```python
# 自定义分析类型
custom_analyzer = LLMAnalyzer(
    analysis_types=['temperature_analysis', 'custom_metric'],
    model='gpt-4',
    temperature=0.1
)

# 批量分析
analyses = analyzer.analyze_multiple_scenarios(scenarios_data)

# 生成优化报告
report = analyzer.generate_comprehensive_report(data_collector)
```
