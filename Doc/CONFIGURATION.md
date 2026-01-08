# 配置参考

本文档详细说明Sustain-LC LLM集成演示系统的所有配置选项和参数。

## 📁 配置文件结构

### 主要配置文件

```
LLM_Integrated/
├── config/
│   ├── default.yaml          # 默认配置
│   ├── development.yaml      # 开发环境配置
│   ├── production.yaml       # 生产环境配置
│   └── custom.yaml          # 自定义配置 (可选)
├── app.py                    # 主应用入口
└── requirements.txt          # 依赖包列表
```

### 配置加载优先级

1. **环境变量** (最高优先级)
2. **自定义配置文件** (`custom.yaml`)
3. **环境特定配置** (`development.yaml`/`production.yaml`)
4. **默认配置** (`default.yaml`) (最低优先级)

## ⚙️ 核心配置参数

### 环境配置 (Environment)

```yaml
# config/default.yaml
environment:
  # Sustain-LC环境设置
  env_name: "SmallFrontierModel"          # 环境名称
  reward_version: 2                       # 奖励函数版本 (1, 2)
  exogen_gen_v: 2                         # 外生变量生成器版本 (1, 2)
  random_seed: 123                        # 随机种子 (0表示不设置)

  # FMU仿真设置
  fmu_path: "LC_Frontier_5Cabinet_4_17_25.fmu"  # FMU文件路径
  start_time: 0.0                         # 仿真开始时间 (秒)
  stop_time: 86400.0                      # 仿真结束时间 (秒)
  step_size: 15.0                         # 仿真步长 (秒)

  # 奖励函数设置
  use_reward_shaping: "reward_shaping_v2"  # 奖励整形方法
  reward_weights:                          # 奖励权重 (仅v2)
    temperature_weight: 3.0
    stability_weight: 1.0

  # 观察空间设置
  observation_normalization: true          # 是否归一化观察值
  obs_bounds:                              # 观察值边界
    temp_min: 273.15                       # 温度下限 (K)
    temp_max: 373.15                       # 温度上限 (K)
    power_min: 0.0                         # 功率下限 (W)
    power_max: 1000000.0                   # 功率上限 (W)
```

### 模型配置 (Model)

```yaml
model:
  # RL模型设置
  rl_model:
    directory: "MA_CA_PPO_preTrained/SmallFrontierModel/"
    run_num_pretrained: 3
    load_checkpoint: true

  # CA-PPO超参数
  ca_ppo:
    state_dim: 6                          # 状态维度
    action_dim: 5                         # 动作维度 (CDU)
    num_centralized_actions: 5             # 集中动作数量

    # 优化器设置
    lr_actor: 0.0003                      # Actor学习率
    lr_critic: 0.001                      # Critic学习率

    # PPO参数
    gamma: 0.8                            # 折扣因子
    eps_clip: 0.2                         # PPO裁剪参数
    k_epochs: 50                          # 每次更新的epoch数

    # 探索设置
    action_std_init: 0.6                  # 初始动作标准差
    action_std_decay_rate: 0.05           # 标准差衰减率
    min_action_std: 0.1                   # 最小标准差

  # CT模型设置
  ct_model:
    state_dim: 4                          # CT状态维度
    action_dim: 9                         # CT动作维度 (离散)
    num_centralized_actions: 1

    # 动作解码映射
    action_decoding:
      0: -0.20
      1: -0.15
      2: -0.10
      3: -0.05
      4: 0.00
      5: 0.05
      6: 0.10
      7: 0.15
      8: 0.20
```

### LLM配置 (LLM)

```yaml
llm:
  # OpenAI API设置
  api:
    base_url: "https://api.openai.com/v1"
    timeout: 30                         # 请求超时 (秒)
    max_retries: 3                      # 最大重试次数
    retry_delay: 1                      # 重试延迟 (秒)

  # 模型设置
  model:
    primary: "gpt-4o-mini"               # 主模型
    fallback: "gpt-3.5-turbo"            # 备用模型
    max_tokens: 800                      # 最大token数
    temperature: 0.3                     # 生成温度
    top_p: 1.0                          # Top-p采样
    frequency_penalty: 0.0               # 频率惩罚
    presence_penalty: 0.0                # 存在惩罚

  # 分析设置
  analysis:
    enabled: true                        # 启用LLM分析
    interval: 100                        # 分析间隔 (步)
    context_window: 50                   # 上下文窗口大小
    analysis_types:                      # 启用的分析类型
      - "temperature_analysis"
      - "efficiency_analysis"
      - "optimization_suggestions"
      - "risk_assessment"

    # 提示模板
    prompts:
      temperature_analysis: |
        你是数据中心液冷系统专家，请分析温度控制情况：
        当前各机柜温度: {temperatures}
        温度稳定性: {stability}
        请给出专业分析和建议。

      efficiency_analysis: |
        分析系统能效表现：
        总功率消耗: {power}W
        冷却塔效率: {ct_efficiency}
        请评估能效水平并提出改进建议。

  # 缓存设置
  cache:
    enabled: true                        # 启用缓存
    max_size: 1000                       # 最大缓存条目数
    ttl: 3600                            # 缓存生存时间 (秒)
    compression: true                    # 启用压缩

  # 成本控制
  cost_control:
    max_daily_cost: 10.0                 # 每日最大成本 ($)
    alert_threshold: 0.8                 # 告警阈值 (占预算比例)
    monthly_budget: 100.0                # 月度预算 ($)
```

### 可视化配置 (Visualization)

```yaml
visualization:
  # 通用设置
  theme: "plotly_white"                  # 图表主题
  height: 400                           # 默认图表高度
  width: null                           # 图表宽度 (null=自适应)
  font_size: 12                         # 字体大小

  # 实时更新设置
  realtime:
    enabled: true                       # 启用实时更新
    update_interval: 100                # 更新间隔 (毫秒)
    max_points: 1000                    # 最大显示点数
    animation_duration: 500             # 动画持续时间

  # 图表配置
  charts:
    temperature:
      enabled: true
      title: "机柜温度趋势"
      y_axis_label: "温度 (°C)"
      colors: ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd"]
      line_width: 2

    power:
      enabled: true
      title: "功率消耗分析"
      y_axis_label: "功率 (W)"
      show_ct_power: true
      stacked: false

    control:
      enabled: true
      title: "控制动作趋势"
      y_axis_label: "控制值"
      normalize: true

    rewards:
      enabled: true
      title: "奖励函数趋势"
      y_axis_label: "奖励值"
      show_moving_average: true
      window_size: 20

  # 仪表盘设置
  dashboard:
    layout: "grid"                       # 布局类型: grid, tabs, columns
    columns: 2                          # 列数 (grid布局)
    refresh_rate: 1000                  # 刷新频率 (毫秒)

    # 组件配置
    components:
      temperature_plot:
        position: [0, 0]
        size: [1, 1]

      power_plot:
        position: [0, 1]
        size: [1, 1]

      llm_analysis:
        position: [1, 0]
        size: [2, 1]

      performance_metrics:
        position: [1, 1]
        size: [1, 1]
```

### 性能配置 (Performance)

```yaml
performance:
  # 内存管理
  memory:
    max_usage_mb: 2048                  # 最大内存使用 (MB)
    gc_threshold: 1000                  # GC阈值 (MB)
    enable_pool: true                   # 启用内存池
    pool_size: 100                      # 池大小

    # 数据压缩
    compression:
      enabled: true
      method: "adaptive"                 # 压缩方法: adaptive, rle, delta
      threshold: 0.1                    # 压缩阈值
      ratio: 0.5                        # 目标压缩比例

  # 计算优化
  computation:
    # GPU设置
    gpu:
      enabled: true                     # 启用GPU
      device: "auto"                    # 设备选择: auto, cuda, cpu
      memory_fraction: 0.8              # GPU内存使用比例

    # 并行处理
    parallel:
      enabled: true                     # 启用并行处理
      max_workers: 4                    # 最大工作线程数
      batch_size: 32                    # 批处理大小

    # 向量化
    vectorization:
      enabled: true                     # 启用向量化
      backend: "numba"                  # 后端: numba, numpy

  # API优化
  api:
    # 连接池
    connection_pool:
      max_size: 10                      # 最大连接数
      timeout: 30                       # 连接超时

    # 批量处理
    batching:
      enabled: true                     # 启用批量处理
      max_batch_size: 5                 # 最大批次大小
      delay: 0.1                        # 批处理延迟

    # 速率限制
    rate_limiting:
      requests_per_minute: 60           # 每分钟请求数
      burst_limit: 10                   # 突发限制

  # 监控设置
  monitoring:
    enabled: true                       # 启用性能监控
    interval: 5                         # 监控间隔 (秒)
    metrics:                            # 启用的指标
      - "cpu_usage"
      - "memory_usage"
      - "disk_io"
      - "network_io"
      - "api_latency"

    # 告警阈值
    alerts:
      cpu_threshold: 80                 # CPU使用率阈值 (%)
      memory_threshold: 90              # 内存使用率阈值 (%)
      latency_threshold: 5.0            # 响应时间阈值 (秒)

  # 缓存配置
  caching:
    enabled: true                       # 启用缓存
    backend: "memory"                   # 缓存后端: memory, redis, file
    max_size: 1000                      # 最大缓存大小
    ttl: 3600                           # 默认TTL (秒)

    # Redis配置 (当backend=redis时)
    redis:
      host: "localhost"
      port: 6379
      db: 0
      password: null
```

### 应用配置 (Application)

```yaml
application:
  # 服务器设置
  server:
    host: "0.0.0.0"                    # 监听地址
    port: 8501                         # 监听端口
    debug: false                       # 调试模式
    workers: 1                         # 工作进程数

    # SSL设置
    ssl:
      enabled: false
      cert_file: null
      key_file: null

    # CORS设置
    cors:
      enabled: true
      origins: ["*"]                    # 允许的源
      methods: ["GET", "POST", "PUT", "DELETE"]
      headers: ["*"]

  # 日志配置
  logging:
    level: "INFO"                       # 日志级别
    format: "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    file: "logs/app.log"                # 日志文件路径
    max_size: "10MB"                    # 最大文件大小
    backup_count: 5                     # 备份文件数量

    # 日志处理器
    handlers:
      - type: "file"
        level: "DEBUG"
      - type: "console"
        level: "INFO"
      - type: "syslog"
        level: "WARNING"

  # 数据库配置 (可选)
  database:
    enabled: false
    type: "sqlite"                      # 数据库类型
    url: "sqlite:///data/app.db"        # 数据库URL

    # 连接池设置
    pool:
      max_connections: 10
      min_connections: 1
      max_idle_time: 300

  # 安全配置
  security:
    # API密钥
    api_keys:
      enabled: true
      required: true
      header_name: "X-API-Key"

    # 速率限制
    rate_limiting:
      enabled: true
      requests_per_minute: 60
      burst_limit: 10

    # 数据验证
    validation:
      enabled: true
      strict_mode: false

  # 功能开关
  features:
    llm_analysis: true                  # LLM分析功能
    realtime_visualization: true        # 实时可视化
    performance_monitoring: true        # 性能监控
    data_export: true                   # 数据导出
    api_access: true                    # API访问
    user_management: false              # 用户管理
```

## 🔧 配置管理工具

### 配置验证器

```python
# config_validator.py
import yaml
import jsonschema
from typing import Dict, Any
import os

class ConfigValidator:
    """配置验证器"""

    def __init__(self):
        self.schema = self._load_schema()

    def _load_schema(self) -> Dict[str, Any]:
        """加载配置schema"""
        schema_path = os.path.join(os.path.dirname(__file__), 'config_schema.yaml')
        with open(schema_path, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f)

    def validate(self, config: Dict[str, Any]) -> bool:
        """验证配置"""
        try:
            jsonschema.validate(config, self.schema)
            return True
        except jsonschema.ValidationError as e:
            print(f"配置验证失败: {e.message}")
            print(f"路径: {e.absolute_path}")
            return False
        except Exception as e:
            print(f"配置验证错误: {e}")
            return False

    def get_defaults(self) -> Dict[str, Any]:
        """获取默认配置"""
        # 返回schema中的默认值
        return self._extract_defaults(self.schema)

    def _extract_defaults(self, schema: Dict[str, Any]) -> Dict[str, Any]:
        """递归提取默认值"""
        defaults = {}

        if 'properties' in schema:
            for prop_name, prop_schema in schema['properties'].items():
                if 'default' in prop_schema:
                    defaults[prop_name] = prop_schema['default']
                elif 'properties' in prop_schema:
                    defaults[prop_name] = self._extract_defaults(prop_schema)

        return defaults
```

### 配置加载器

```python
# config_loader.py
import yaml
import os
from typing import Dict, Any, Optional
from pathlib import Path

class ConfigLoader:
    """配置加载器"""

    def __init__(self, config_dir: str = "config"):
        self.config_dir = Path(config_dir)
        self.config_dir.mkdir(exist_ok=True)

        # 环境映射
        self.env_mapping = {
            'development': 'development.yaml',
            'production': 'production.yaml',
            'testing': 'testing.yaml'
        }

    def load_config(self, environment: str = 'development',
                   custom_config: Optional[str] = None) -> Dict[str, Any]:
        """加载配置"""

        # 1. 加载默认配置
        config = self._load_file('default.yaml')

        # 2. 加载环境特定配置
        env_file = self.env_mapping.get(environment, f'{environment}.yaml')
        env_config = self._load_file(env_file)
        self._deep_update(config, env_config)

        # 3. 加载自定义配置
        if custom_config:
            custom_config_data = self._load_file(custom_config)
            self._deep_update(config, custom_config_data)

        # 4. 应用环境变量覆盖
        config = self._apply_env_overrides(config)

        return config

    def _load_file(self, filename: str) -> Dict[str, Any]:
        """加载配置文件"""
        file_path = self.config_dir / filename

        if not file_path.exists():
            return {}

        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                return yaml.safe_load(f) or {}
        except Exception as e:
            print(f"加载配置文件 {filename} 失败: {e}")
            return {}

    def _deep_update(self, base: Dict[str, Any], update: Dict[str, Any]) -> None:
        """深度更新字典"""
        for key, value in update.items():
            if isinstance(value, dict) and key in base and isinstance(base[key], dict):
                self._deep_update(base[key], value)
            else:
                base[key] = value

    def _apply_env_overrides(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """应用环境变量覆盖"""
        # 环境变量映射
        env_mappings = {
            'OPENAI_API_KEY': ['llm', 'api', 'key'],
            'OPENAI_API_MODEL': ['llm', 'model', 'primary'],
            'STREAMLIT_SERVER_PORT': ['application', 'server', 'port'],
            'LOG_LEVEL': ['application', 'logging', 'level'],
        }

        for env_var, config_path in env_mappings.items():
            env_value = os.environ.get(env_var)
            if env_value is not None:
                self._set_nested_value(config, config_path, self._parse_env_value(env_value))

        return config

    def _set_nested_value(self, config: Dict[str, Any], path: list, value: Any) -> None:
        """设置嵌套字典值"""
        current = config
        for key in path[:-1]:
            if key not in current:
                current[key] = {}
            current = current[key]
        current[path[-1]] = value

    def _parse_env_value(self, value: str) -> Any:
        """解析环境变量值"""
        # 尝试转换为适当的类型
        if value.lower() in ('true', 'false'):
            return value.lower() == 'true'
        elif value.isdigit():
            return int(value)
        elif value.replace('.', '', 1).isdigit():
            return float(value)
        else:
            return value

    def save_config(self, config: Dict[str, Any], filename: str) -> None:
        """保存配置"""
        file_path = self.config_dir / filename

        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                yaml.dump(config, f, default_flow_style=False, allow_unicode=True)
            print(f"配置已保存到 {file_path}")
        except Exception as e:
            print(f"保存配置失败: {e}")
```

## 🌍 环境变量参考

### 必需的环境变量

| 变量名 | 描述 | 示例值 |
|--------|------|--------|
| `OPENAI_API_KEY` | OpenAI API密钥 | `sk-...` |
| `PYTHONPATH` | Python路径 | `/app` |

### 可选的环境变量

| 变量名 | 描述 | 默认值 | 示例值 |
|--------|------|--------|--------|
| `OPENAI_API_MODEL` | LLM模型 | `gpt-3.5-turbo` | `gpt-4o-mini` |
| `STREAMLIT_SERVER_PORT` | Streamlit端口 | `8501` | `8080` |
| `STREAMLIT_SERVER_HEADLESS` | 无头模式 | `false` | `true` |
| `LOG_LEVEL` | 日志级别 | `INFO` | `DEBUG` |
| `MAX_STEPS` | 最大仿真步数 | `1000` | `500` |
| `LLM_ANALYSIS_INTERVAL` | LLM分析间隔 | `100` | `50` |

### 高级环境变量

```bash
# 性能调优
export MAX_WORKERS=4
export MEMORY_LIMIT=2048
export GPU_ENABLED=true

# 缓存配置
export CACHE_ENABLED=true
export CACHE_SIZE=1000
export CACHE_TTL=3600

# API配置
export API_TIMEOUT=30
export API_MAX_RETRIES=3
export API_BATCH_SIZE=5

# 监控配置
export METRICS_ENABLED=true
export METRICS_PORT=9090
export ALERT_CPU_THRESHOLD=80
```

## 🔄 配置热重载

### 运行时配置更新

```python
# config_manager.py
import time
import threading
from pathlib import Path
from config_loader import ConfigLoader

class ConfigManager:
    """配置管理器，支持热重载"""

    def __init__(self, config_dir: str = "config"):
        self.config_loader = ConfigLoader(config_dir)
        self.current_config = {}
        self.config_mtime = {}  # 文件修改时间
        self.callbacks = []     # 配置变更回调

        # 启动文件监控线程
        self.monitor_thread = threading.Thread(target=self._monitor_config_files, daemon=True)
        self.monitor_thread.start()

    def load_config(self, environment: str = 'development') -> Dict[str, Any]:
        """加载配置"""
        self.current_config = self.config_loader.load_config(environment)

        # 记录文件修改时间
        self._update_file_mtimes()

        return self.current_config

    def get_config(self, key_path: str = None):
        """获取配置值"""
        if key_path is None:
            return self.current_config

        # 支持点分隔的键路径，如 "llm.model.primary"
        keys = key_path.split('.')
        value = self.current_config

        try:
            for key in keys:
                value = value[key]
            return value
        except KeyError:
            return None

    def set_config(self, key_path: str, value: Any) -> None:
        """设置配置值"""
        keys = key_path.split('.')
        config = self.current_config

        # 导航到父级字典
        for key in keys[:-1]:
            if key not in config:
                config[key] = {}
            config = config[key]

        # 设置值
        config[keys[-1]] = value

        # 触发回调
        self._notify_callbacks(key_path, value)

    def add_callback(self, callback):
        """添加配置变更回调"""
        self.callbacks.append(callback)

    def _notify_callbacks(self, key_path: str, value: Any):
        """通知所有回调"""
        for callback in self.callbacks:
            try:
                callback(key_path, value)
            except Exception as e:
                print(f"配置回调执行失败: {e}")

    def _update_file_mtimes(self):
        """更新文件修改时间记录"""
        for config_file in self.config_loader.config_dir.glob('*.yaml'):
            self.config_mtime[config_file.name] = config_file.stat().st_mtime

    def _monitor_config_files(self):
        """监控配置文件变更"""
        while True:
            try:
                changed_files = []

                # 检查文件修改时间
                for config_file in self.config_loader.config_dir.glob('*.yaml'):
                    current_mtime = config_file.stat().st_mtime
                    last_mtime = self.config_mtime.get(config_file.name, 0)

                    if current_mtime > last_mtime:
                        changed_files.append(config_file.name)
                        self.config_mtime[config_file.name] = current_mtime

                # 如果有文件变更，重新加载配置
                if changed_files:
                    print(f"检测到配置文件变更: {', '.join(changed_files)}")
                    old_config = self.current_config.copy()
                    self.load_config()

                    # 通知变更
                    self._notify_config_changes(old_config)

            except Exception as e:
                print(f"配置文件监控错误: {e}")

            time.sleep(5)  # 每5秒检查一次

    def _notify_config_changes(self, old_config):
        """通知配置变更"""
        # 简单的变更检测
        changes = []
        self._find_config_changes(old_config, self.current_config, changes, [])

        for change in changes:
            self._notify_callbacks('.'.join(change['path']), change['new_value'])

    def _find_config_changes(self, old, new, changes, path):
        """递归查找配置变更"""
        if isinstance(old, dict) and isinstance(new, dict):
            for key in set(old.keys()) | set(new.keys()):
                new_path = path + [key]
                if key not in old:
                    changes.append({'path': new_path, 'old_value': None, 'new_value': new[key]})
                elif key not in new:
                    changes.append({'path': new_path, 'old_value': old[key], 'new_value': None})
                elif old[key] != new[key]:
                    if isinstance(old[key], dict) or isinstance(new[key], dict):
                        self._find_config_changes(old[key], new[key], changes, new_path)
                    else:
                        changes.append({'path': new_path, 'old_value': old[key], 'new_value': new[key]})
```

### 配置热重载使用示例

```python
# 使用配置管理器
config_manager = ConfigManager()

# 加载配置
config = config_manager.load_config('development')

# 获取配置值
model_name = config_manager.get_config('llm.model.primary')

# 设置配置值
config_manager.set_config('llm.analysis.interval', 50)

# 添加配置变更回调
def on_llm_config_change(key_path, value):
    if key_path == 'llm.analysis.interval':
        print(f"LLM分析间隔已更改为: {value}")
        # 重新初始化LLM分析器
        update_llm_analyzer(value)

config_manager.add_callback(on_llm_config_change)
```

这个配置系统提供了灵活、可扩展的配置管理能力，支持热重载、多环境配置、环境变量覆盖等高级特性。
