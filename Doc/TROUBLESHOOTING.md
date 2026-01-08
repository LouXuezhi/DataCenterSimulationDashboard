# 故障排除指南

本文档提供了Sustain-LC LLM集成演示系统的常见问题诊断和解决方案。

## 🔍 快速诊断检查表

### 启动前检查

#### 1. 环境依赖检查
```bash
# 检查Python版本
python --version  # 应为 3.9+

# 检查关键包
python -c "import torch; print('PyTorch:', torch.__version__)"
python -c "import gymnasium; print('Gymnasium: OK')"
python -c "import pyfmi; print('PyFMI: OK')"

# 检查FMU文件
ls -la LC_Frontier_5Cabinet_4_17_25.fmu
```

#### 2. API密钥检查
```bash
# 检查环境变量
echo $OPENAI_API_KEY  # 应显示您的API密钥

# 测试API连接
python -c "
import openai
openai.api_key = '$OPENAI_API_KEY'
try:
    response = openai.ChatCompletion.create(
        model='gpt-3.5-turbo',
        messages=[{'role': 'user', 'content': 'Hello'}],
        max_tokens=10
    )
    print('✅ OpenAI API连接正常')
except Exception as e:
    print('❌ API连接失败:', str(e))
"
```

#### 3. 系统资源检查
```bash
# 检查内存
free -h

# 检查磁盘空间
df -h .

# 检查FMU相关依赖 (Linux)
ldd LC_Frontier_5Cabinet_4_17_25.fmu 2>/dev/null || echo "FMU依赖检查"
```

### 运行时诊断

#### 4. 进程监控
```bash
# 查看Python进程
ps aux | grep python

# 查看资源使用
top -p $(pgrep -f "python.*sustain")

# 查看日志 (如果配置了日志)
tail -f logs/app.log
```

## 🚨 常见错误及解决方案

### 错误分类

#### 1. 环境初始化错误

**错误信息**: `Error loading FMU file: [Errno 2] No such file or directory`

**原因**: FMU文件路径不正确或文件不存在

**解决方案**:
```bash
# 检查FMU文件位置
find . -name "*.fmu" -type f

# 设置正确的路径
export FMU_PATH="$(pwd)/LC_Frontier_5Cabinet_4_17_25.fmu"

# 验证文件完整性
ls -la $FMU_PATH
file $FMU_PATH
```

**预防措施**:
- 确保FMU文件与代码在同一目录
- 检查文件权限: `chmod 644 *.fmu`

---

**错误信息**: `pyfmi.fmi.FMUException: The FMU contains no binary for this platform`

**原因**: FMU文件不兼容当前操作系统或架构

**解决方案**:
```bash
# 检查系统信息
uname -a

# 验证FMU兼容性
python -c "
import pyfmi as fmi
try:
    model = fmi.load_fmu('LC_Frontier_5Cabinet_4_17_25.fmu', kind='CS', log_level=4)
    print('✅ FMU加载成功')
except Exception as e:
    print('❌ FMU加载失败:', str(e))
"
```

---

**错误信息**: `ModuleNotFoundError: No module named 'pyfmi'`

**原因**: PyFMI包未正确安装

**解决方案**:
```bash
# 重新安装PyFMI
pip uninstall pyfmi
pip install pyfmi

# 或者使用conda
conda install -c conda-forge pyfmi

# 验证安装
python -c "import pyfmi; print('PyFMI版本:', pyfmi.__version__)"
```

#### 2. 内存和性能错误

**错误信息**: `MemoryError: Unable to allocate array`

**原因**: 系统内存不足或数组过大

**解决方案**:
```python
# 减少仿真规模
MAX_STEPS = 500  # 从1000减少到500
VISUALIZATION_MAX_POINTS = 500  # 限制可视化数据点

# 启用数据压缩
DATA_COMPRESSION = True
COMPRESSION_RATIO = 0.5

# 监控内存使用
import psutil
import os

def check_memory_usage():
    process = psutil.Process(os.getpid())
    memory_mb = process.memory_info().rss / 1024 / 1024
    print(f"当前内存使用: {memory_mb:.1f} MB")

    if memory_mb > 2000:  # 2GB阈值
        print("⚠️ 内存使用过高，建议减少数据量")
        return True
    return False
```

**预防措施**:
- 使用数据分批处理
- 定期清理不需要的数据
- 监控内存使用趋势

---

**错误信息**: `RuntimeError: CUDA out of memory`

**原因**: GPU内存不足

**解决方案**:
```python
# 强制使用CPU
import torch
device = torch.device('cpu')
print("使用CPU模式")

# 或者减少批次大小
BATCH_SIZE = 16  # 从32减少到16

# 清理GPU缓存
if torch.cuda.is_available():
    torch.cuda.empty_cache()
```

#### 3. LLM API相关错误

**错误信息**: `openai.error.AuthenticationError: No API key provided`

**原因**: API密钥未设置或无效

**解决方案**:
```bash
# 设置环境变量
export OPENAI_API_KEY="sk-your-actual-api-key-here"

# 验证密钥格式
if [[ $OPENAI_API_KEY == sk-* ]]; then
    echo "✅ API密钥格式正确"
else
    echo "❌ API密钥格式错误"
fi

# 测试API调用
python -c "
import openai
openai.api_key = '$OPENAI_API_KEY'
try:
    response = openai.ChatCompletion.create(
        model='gpt-3.5-turbo',
        messages=[{'role': 'user', 'content': 'test'}],
        max_tokens=5
    )
    print('✅ API密钥有效')
except openai.error.AuthenticationError:
    print('❌ API密钥无效')
except Exception as e:
    print('❌ API调用失败:', str(e))
"
```

---

**错误信息**: `openai.error.RateLimitError: Rate limit exceeded`

**原因**: API调用频率过高

**解决方案**:
```python
# 增加调用间隔
LLM_ANALYSIS_INTERVAL = 200  # 从100增加到200

# 实现指数退避重试
import time
import random

def call_with_retry(func, max_retries=3, base_delay=1):
    for attempt in range(max_retries):
        try:
            return func()
        except openai.error.RateLimitError:
            if attempt < max_retries - 1:
                delay = base_delay * (2 ** attempt) + random.uniform(0, 1)
                print(f"速率限制，等待 {delay:.1f} 秒后重试...")
                time.sleep(delay)
            else:
                raise

# 使用示例
result = call_with_retry(lambda: openai.ChatCompletion.create(...))
```

---

**错误信息**: `openai.error.APIError: The server is overloaded`

**原因**: OpenAI服务器过载

**解决方案**:
```python
# 增加重试次数和延迟
MAX_RETRIES = 5
BASE_DELAY = 2

# 使用备用模型
FALLBACK_MODELS = ['gpt-3.5-turbo', 'gpt-3.5-turbo-16k']

def robust_api_call(messages, model=None):
    models_to_try = [model] + FALLBACK_MODELS if model else FALLBACK_MODELS

    for try_model in models_to_try:
        try:
            return openai.ChatCompletion.create(
                model=try_model,
                messages=messages,
                max_tokens=800,
                temperature=0.3
            )
        except openai.error.APIError as e:
            if "overloaded" in str(e).lower():
                print(f"模型 {try_model} 过载，尝试下一个...")
                continue
            else:
                raise
```

#### 4. 可视化和界面错误

**错误信息**: `[Errno 48] Address already in use`

**原因**: 端口被占用

**解决方案**:
```bash
# 查找占用端口的进程
lsof -i :8501

# 杀死进程
kill -9 $(lsof -t -i :8501)

# 或者使用不同端口
export STREAMLIT_SERVER_PORT=8502
streamlit run app.py --server.port 8502
```

---

**错误信息**: `PlotlyError: Something went wrong with plotly.js`

**原因**: Plotly.js加载失败或版本冲突

**解决方案**:
```python
# 更新Plotly
pip install --upgrade plotly

# 清理缓存
rm -rf ~/.plotly/.plotly_cache

# 使用离线模式
import plotly.offline as pyo
pyo.init_notebook_mode(connected=False)

# 或者降级版本
pip install plotly==5.17.0
```

#### 5. 数据处理错误

**错误信息**: `ValueError: could not convert string to float`

**原因**: 数据格式错误或缺失值

**解决方案**:
```python
def safe_float_convert(value, default=0.0):
    """安全的数据转换"""
    try:
        return float(value)
    except (ValueError, TypeError):
        print(f"⚠️ 转换失败，使用默认值: {default}")
        return default

# 数据清理函数
def clean_sensor_data(data):
    """清理传感器数据"""
    cleaned = {}

    for key, value in data.items():
        if isinstance(value, (int, float)):
            cleaned[key] = safe_float_convert(value)
        elif isinstance(value, str):
            cleaned[key] = safe_float_convert(value.replace(',', ''))
        else:
            cleaned[key] = 0.0

    return cleaned
```

---

**错误信息**: `KeyError: 'cdu-cabinet-1'`

**原因**: 观察空间结构不匹配

**解决方案**:
```python
def validate_observation_space(obs):
    """验证观察空间结构"""
    required_keys = [f'cdu-cabinet-{i}' for i in range(1, 6)] + ['cooling-tower-1']

    missing_keys = [key for key in required_keys if key not in obs]
    if missing_keys:
        print(f"⚠️ 缺少观察键: {missing_keys}")
        # 添加默认值
        for key in missing_keys:
            obs[key] = np.zeros(6) if 'cdu' in key else np.zeros(4)

    return obs

# 在环境步骤后使用
obs = validate_observation_space(obs)
```

## 🛠️ 高级调试技巧

### 1. 启用详细日志

```python
import logging

# 配置详细日志
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('debug.log'),
        logging.StreamHandler()
    ]
)

# 启用第三方库调试
logging.getLogger('pyfmi').setLevel(logging.DEBUG)
logging.getLogger('openai').setLevel(logging.DEBUG)
logging.getLogger('streamlit').setLevel(logging.INFO)
```

### 2. 性能分析

```python
import cProfile
import pstats
from io import StringIO

def profile_function(func):
    """函数性能分析装饰器"""
    def wrapper(*args, **kwargs):
        pr = cProfile.Profile()
        pr.enable()

        result = func(*args, **kwargs)

        pr.disable()
        s = StringIO()
        sortby = 'cumulative'
        ps = pstats.Stats(pr, stream=s).sort_stats(sortby)
        ps.print_stats()
        print(s.getvalue())

        return result
    return wrapper

# 使用示例
@profile_function
def run_simulation():
    # 您的仿真代码
    pass
```

### 3. 内存分析

```python
import tracemalloc
import gc

def memory_analysis():
    """内存使用分析"""
    tracemalloc.start()

    # 您的代码
    run_simulation()

    # 获取内存统计
    current, peak = tracemalloc.get_traced_memory()
    print(f"当前内存使用: {current / 1024 / 1024:.1f} MB")
    print(f"峰值内存使用: {peak / 1024 / 1024:.1f} MB")

    # 获取最大内存使用者
    stats = tracemalloc.take_snapshot().statistics('lineno')
    for stat in stats[:10]:
        print(stat)

    tracemalloc.stop()

# 垃圾回收分析
def gc_analysis():
    """垃圾回收分析"""
    print("GC统计:")
    gc.set_debug(gc.DEBUG_STATS)
    collected = gc.collect()
    print(f"回收对象数: {collected}")

    # 显示GC对象类型
    for obj_type, count in gc.get_count():
        print(f"{obj_type}: {count}")
```

### 4. 系统监控脚本

```bash
#!/bin/bash
# system_monitor.sh

echo "=== 系统监控报告 ==="
echo "时间: $(date)"
echo ""

echo "CPU使用率:"
top -bn1 | grep "Cpu(s)" | sed "s/.*, *\([0-9.]*\)%* id.*/\1/" | awk '{print 100 - $1"%"}'
echo ""

echo "内存使用率:"
free | grep Mem | awk '{printf "%.1f%%\n", $3/$2 * 100.0}'
echo ""

echo "磁盘使用率:"
df -h . | tail -1 | awk '{print $5}'
echo ""

echo "网络连接:"
netstat -tuln | grep LISTEN | wc -l
echo ""

echo "活跃进程:"
ps aux --no-headers | wc -l
echo ""

# 检查关键进程
if pgrep -f "streamlit" > /dev/null; then
    echo "✅ Streamlit运行正常"
else
    echo "❌ Streamlit未运行"
fi

if pgrep -f "python.*sustain" > /dev/null; then
    echo "✅ Python仿真进程运行正常"
else
    echo "❌ Python仿真进程未运行"
fi
```

### 5. 自动化诊断脚本

```python
#!/usr/bin/env python3
"""
自动诊断脚本
"""

import sys
import subprocess
import importlib
import os

class SystemDiagnoser:
    """系统自动诊断"""

    def __init__(self):
        self.issues = []
        self.warnings = []

    def check_python_version(self):
        """检查Python版本"""
        version = sys.version_info
        if version.major < 3 or (version.major == 3 and version.minor < 9):
            self.issues.append(f"Python版本过低: {version.major}.{version.minor}，需要3.9+")
        else:
            print("✅ Python版本检查通过")

    def check_dependencies(self):
        """检查依赖包"""
        required_packages = [
            'torch', 'gymnasium', 'pyfmi', 'openai',
            'plotly', 'streamlit', 'pandas', 'numpy'
        ]

        for package in required_packages:
            try:
                importlib.import_module(package)
                print(f"✅ {package} 已安装")
            except ImportError:
                self.issues.append(f"缺少依赖包: {package}")

    def check_files(self):
        """检查必要文件"""
        required_files = [
            'LC_Frontier_5Cabinet_4_17_25.fmu',
            'frontier_env.py',
            'ca_ppo.py'
        ]

        for file_path in required_files:
            if os.path.exists(file_path):
                print(f"✅ {file_path} 存在")
            else:
                self.issues.append(f"缺少文件: {file_path}")

    def check_api_key(self):
        """检查API密钥"""
        api_key = os.environ.get('OPENAI_API_KEY')
        if not api_key:
            self.issues.append("未设置OPENAI_API_KEY环境变量")
        elif not api_key.startswith('sk-'):
            self.warnings.append("OPENAI_API_KEY格式可能不正确")
        else:
            print("✅ OpenAI API密钥已设置")

    def check_fmu_loading(self):
        """检查FMU加载能力"""
        try:
            import pyfmi as fmi
            model = fmi.load_fmu('LC_Frontier_5Cabinet_4_17_25.fmu', kind='CS', log_level=0)
            print("✅ FMU文件加载成功")
            model = None  # 释放资源
        except Exception as e:
            self.issues.append(f"FMU加载失败: {str(e)}")

    def check_memory(self):
        """检查系统内存"""
        try:
            import psutil
            memory = psutil.virtual_memory()
            memory_gb = memory.total / (1024**3)

            if memory_gb < 8:
                self.warnings.append(f"系统内存较小: {memory_gb:.1f}GB，建议8GB以上")
            else:
                print("✅ 系统内存充足")
        except ImportError:
            self.warnings.append("无法检查内存使用psutil包")

    def run_diagnosis(self):
        """运行完整诊断"""
        print("🔍 开始系统诊断...")
        print("=" * 50)

        self.check_python_version()
        self.check_dependencies()
        self.check_files()
        self.check_api_key()
        self.check_fmu_loading()
        self.check_memory()

        print("\n" + "=" * 50)

        if self.issues:
            print("❌ 发现问题:")
            for issue in self.issues:
                print(f"  - {issue}")
        else:
            print("✅ 未发现严重问题")

        if self.warnings:
            print("\n⚠️ 警告信息:")
            for warning in self.warnings:
                print(f"  - {warning}")

        return len(self.issues) == 0

def main():
    diagnoser = SystemDiagnoser()
    success = diagnoser.run_diagnosis()

    if success:
        print("\n🎉 系统诊断通过，可以开始使用！")
        return 0
    else:
        print("\n❌ 请解决上述问题后再试")
        return 1

if __name__ == "__main__":
    sys.exit(main())
```

## 📞 获取帮助

### 社区支持

1. **GitHub Issues**: https://github.com/HewlettPackard/sustain-lc/issues
2. **Stack Overflow**: 使用标签 `sustain-lc` `reinforcement-learning`
3. **邮件列表**: sustain-lc@hp.com

### 调试信息收集

运行以下命令收集完整的调试信息：

```bash
# 创建调试报告
cat > debug_report.sh << 'EOF'
#!/bin/bash
echo "=== Sustain-LC 调试报告 ==="
echo "生成时间: $(date)"
echo ""

echo "=== 系统信息 ==="
uname -a
echo ""

echo "=== Python版本 ==="
python --version
python -c "import sys; print('Python路径:', sys.executable)"
echo ""

echo "=== 环境变量 ==="
env | grep -E "(OPENAI|STREAMLIT|PYTHON)" | head -10
echo ""

echo "=== 关键文件状态 ==="
ls -la LC_Frontier_5Cabinet_4_17_25.fmu 2>/dev/null || echo "FMU文件不存在"
ls -la frontier_env.py 2>/dev/null || echo "环境文件不存在"
echo ""

echo "=== 依赖包检查 ==="
python -c "
try:
    import torch; print('PyTorch:', torch.__version__)
except: print('PyTorch: 未安装')

try:
    import pyfmi; print('PyFMI:', pyfmi.__version__)
except: print('PyFMI: 未安装')

try:
    import openai; print('OpenAI:', openai.__version__)
except: print('OpenAI: 未安装')
"
echo ""

echo "=== 内存状态 ==="
free -h
echo ""

echo "=== 磁盘状态 ==="
df -h .
echo ""

echo "=== 进程状态 ==="
ps aux | head -5
echo ""

echo "=== 网络连接 ==="
ping -c 1 google.com &>/dev/null && echo "网络连接正常" || echo "网络连接异常"
EOF

chmod +x debug_report.sh
./debug_report.sh > debug_report_$(date +%Y%m%d_%H%M%S).txt
```

将生成的调试报告发送给技术支持团队，他们将能够更快地帮助您解决问题。
