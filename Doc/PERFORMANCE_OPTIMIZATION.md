# 性能优化指南

本文档提供了优化Sustain-LC LLM集成演示系统性能的完整指南，包括内存优化、计算加速、API调用优化等。

## 📊 性能基准测试

### 基准测试脚本

```python
#!/usr/bin/env python3
"""
性能基准测试脚本
"""

import time
import psutil
import tracemalloc
from collections import defaultdict
import threading

class PerformanceBenchmark:
    """性能基准测试"""

    def __init__(self):
        self.metrics = defaultdict(list)
        self.process = psutil.Process()

    def start_monitoring(self):
        """开始性能监控"""
        tracemalloc.start()
        self.start_time = time.time()
        self.start_memory = self.process.memory_info().rss

    def record_metric(self, name, value):
        """记录性能指标"""
        self.metrics[name].append(value)

    def get_system_stats(self):
        """获取系统统计信息"""
        return {
            'cpu_percent': self.process.cpu_percent(),
            'memory_mb': self.process.memory_info().rss / 1024 / 1024,
            'threads': self.process.num_threads(),
            'open_files': len(self.process.open_files())
        }

    def finalize(self):
        """结束监控并生成报告"""
        end_time = time.time()
        end_memory = self.process.memory_info().rss

        current, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()

        report = {
            'total_time': end_time - self.start_time,
            'memory_delta': (end_memory - self.start_memory) / 1024 / 1024,
            'peak_memory': peak / 1024 / 1024,
            'current_memory': current / 1024 / 1024,
            'metrics': dict(self.metrics)
        }

        return report

def benchmark_basic_simulation(steps=1000):
    """基础仿真性能测试"""

    print("🔬 运行基础仿真性能测试...")
    benchmark = PerformanceBenchmark()
    benchmark.start_monitoring()

    # 初始化环境
    from frontier_env import SmallFrontierModel
    env = SmallFrontierModel(exogen_gen_v=2, use_reward_shaping='reward_shaping_v2')

    # 简单控制策略
    def simple_control(obs):
        actions = {}
        for i in range(1, 6):
            actions[f'cdu-cabinet-{i}'] = np.array([0.0, 0.5, 0.5, 0.5, 0.5])
        actions['cooling-tower-1'] = 4
        return actions

    obs = env.reset()
    total_reward = 0

    for step in range(steps):
        # 记录每100步的性能
        if step % 100 == 0:
            stats = benchmark.get_system_stats()
            benchmark.record_metric('cpu_percent', stats['cpu_percent'])
            benchmark.record_metric('memory_mb', stats['memory_mb'])

        actions = simple_control(obs)
        obs, rewards, done, info = env.step(actions)
        total_reward += sum(rewards.values())

        benchmark.record_metric('step_time', time.time())

    report = benchmark.finalize()
    report['total_reward'] = total_reward
    report['steps_per_second'] = steps / report['total_time']

    return report

def benchmark_llm_integration(steps=500, analysis_interval=100):
    """LLM集成性能测试"""

    print("🤖 运行LLM集成性能测试...")
    benchmark = PerformanceBenchmark()
    benchmark.start_monitoring()

    from llm_analyzer import LLMAnalyzer
    from data_collector import DataCollector
    from frontier_env import SmallFrontierModel

    # 初始化组件
    env = SmallFrontierModel(exogen_gen_v=2, use_reward_shaping='reward_shaping_v2')
    data_collector = DataCollector(max_history=2000)
    llm_analyzer = LLMAnalyzer()

    obs = env.reset()

    for step in range(steps):
        # 记录性能指标
        if step % 50 == 0:
            stats = benchmark.get_system_stats()
            benchmark.record_metric('cpu_percent', stats['cpu_percent'])
            benchmark.record_metric('memory_mb', stats['memory_mb'])

        # 执行仿真步
        actions = generate_random_actions()
        obs, rewards, done, info = env.step(actions)
        data_collector.collect_step_data(step, obs, actions, rewards, info)

        # LLM分析
        if (step + 1) % analysis_interval == 0:
            start_time = time.time()
            try:
                analysis = llm_analyzer.analyze_system_state(data_collector)
                analysis_time = time.time() - start_time
                benchmark.record_metric('llm_analysis_time', analysis_time)
                benchmark.record_metric('llm_success', 1)
            except Exception as e:
                benchmark.record_metric('llm_success', 0)
                print(f"LLM分析失败: {e}")

    report = benchmark.finalize()
    report['steps_per_second'] = steps / report['total_time']

    # 计算LLM性能指标
    llm_times = report['metrics'].get('llm_analysis_time', [])
    llm_successes = report['metrics'].get('llm_success', [])

    if llm_times:
        report['avg_llm_time'] = sum(llm_times) / len(llm_times)
        report['llm_success_rate'] = sum(llm_successes) / len(llm_successes)
    else:
        report['avg_llm_time'] = 0
        report['llm_success_rate'] = 0

    return report

def generate_random_actions():
    """生成随机动作（用于测试）"""
    actions = {}
    for i in range(1, 6):
        actions[f'cdu-cabinet-{i}'] = np.random.uniform(-1, 1, 5)
    actions['cooling-tower-1'] = np.random.randint(0, 9)
    return actions

def print_performance_report(report, test_name):
    """打印性能报告"""

    print(f"\n📊 {test_name} 性能报告")
    print("=" * 50)
    print(f"总运行时间: {report['total_time']:.2f} 秒")
    print(f"内存变化: {report['memory_delta']:+.1f} MB")
    print(f"峰值内存: {report['peak_memory']:.1f} MB")

    if 'steps_per_second' in report:
        print(f"仿真速度: {report['steps_per_second']:.1f} 步/秒")

    if 'avg_llm_time' in report:
        print(f"平均LLM分析时间: {report['avg_llm_time']:.2f} 秒")
        print(f"LLM成功率: {report['llm_success_rate']:.1%}")

    if 'total_reward' in report:
        print(f"累积奖励: {report['total_reward']:.1f}")

    # CPU和内存趋势
    if 'cpu_percent' in report['metrics']:
        cpu_avg = sum(report['metrics']['cpu_percent']) / len(report['metrics']['cpu_percent'])
        print(f"平均CPU使用率: {cpu_avg:.1f}%")

    if 'memory_mb' in report['metrics']:
        mem_max = max(report['metrics']['memory_mb'])
        print(f"最大内存使用: {mem_max:.1f} MB")

def run_full_benchmark():
    """运行完整性能基准测试"""

    print("🚀 开始Sustain-LC性能基准测试")
    print("测试包括：基础仿真、LLM集成、可视化性能")
    print("=" * 60)

    # 测试1：基础仿真性能
    try:
        basic_report = benchmark_basic_simulation(steps=500)
        print_performance_report(basic_report, "基础仿真")
    except Exception as e:
        print(f"❌ 基础仿真测试失败: {e}")

    # 测试2：LLM集成性能
    try:
        llm_report = benchmark_llm_integration(steps=300, analysis_interval=50)
        print_performance_report(llm_report, "LLM集成")
    except Exception as e:
        print(f"❌ LLM集成测试失败: {e}")

    # 性能建议
    print("\n💡 性能优化建议:")
    if basic_report['steps_per_second'] < 10:
        print("- 仿真速度较慢，考虑减少数据收集频率")
    if llm_report.get('avg_llm_time', 0) > 10:
        print("- LLM响应较慢，考虑减少分析频率或使用更快的模型")
    if basic_report['peak_memory'] > 1000:
        print("- 内存使用较高，考虑启用数据压缩")

if __name__ == "__main__":
    import numpy as np
    run_full_benchmark()
```

## ⚡ 性能优化策略

### 1. 内存优化

#### 数据压缩存储

```python
class DataCompressor:
    """数据压缩器"""

    def __init__(self, compression_method='adaptive'):
        self.method = compression_method
        self.baseline_stats = {}

    def compress_temperature_data(self, temp_series, threshold=0.1):
        """压缩温度数据"""
        if len(temp_series) < 3:
            return temp_series

        compressed = [temp_series[0]]  # 保留第一个点

        for temp in temp_series[1:]:
            # 只在变化超过阈值时保存数据点
            if abs(temp - compressed[-1]) > threshold:
                compressed.append(temp)

        return compressed

    def compress_time_series(self, data, method='rle'):
        """通用时间序列压缩"""
        if method == 'rle':
            return self._run_length_encoding(data)
        elif method == 'delta':
            return self._delta_encoding(data)
        elif method == 'adaptive':
            return self._adaptive_compression(data)
        else:
            return data

    def _run_length_encoding(self, data, tolerance=0.01):
        """游程编码压缩"""
        if not data:
            return []

        compressed = []
        current_value = data[0]
        count = 1

        for value in data[1:]:
            if abs(value - current_value) <= tolerance:
                count += 1
            else:
                compressed.append((current_value, count))
                current_value = value
                count = 1

        compressed.append((current_value, count))
        return compressed

    def _delta_encoding(self, data):
        """增量编码"""
        if not data:
            return []

        baseline = data[0]
        deltas = [baseline]

        for value in data[1:]:
            deltas.append(value - baseline)
            baseline = value

        return deltas

    def _adaptive_compression(self, data, max_error=0.05):
        """自适应压缩"""
        if len(data) < 3:
            return data

        compressed = [data[0], data[-1]]  # 保留首尾

        # 简化：使用线性插值检查
        for i in range(1, len(data) - 1):
            # 计算如果移除这个点时的最大误差
            if self._calculate_removal_error(data, i) > max_error:
                compressed.insert(-1, data[i])

        return sorted(compressed)

    def _calculate_removal_error(self, data, index):
        """计算移除数据点后的最大误差"""
        if index <= 0 or index >= len(data) - 1:
            return float('inf')

        # 线性插值
        prev, next_val = data[index - 1], data[index + 1]
        interpolated = prev + (next_val - prev) * 0.5

        return abs(data[index] - interpolated)

    def decompress_data(self, compressed_data, original_length, method='rle'):
        """数据解压缩"""
        if method == 'rle':
            return self._run_length_decoding(compressed_data, original_length)
        elif method == 'delta':
            return self._delta_decoding(compressed_data)
        else:
            return compressed_data

    def _run_length_decoding(self, compressed, target_length):
        """游程解码"""
        decompressed = []
        for value, count in compressed:
            decompressed.extend([value] * count)

        # 调整长度
        if len(decompressed) > target_length:
            decompressed = decompressed[:target_length]
        elif len(decompressed) < target_length:
            # 用最后一个值填充
            last_value = decompressed[-1] if decompressed else 0
            decompressed.extend([last_value] * (target_length - len(decompressed)))

        return decompressed

    def _delta_decoding(self, deltas):
        """增量解码"""
        if not deltas:
            return []

        decoded = [deltas[0]]  # 第一个是基准值

        for delta in deltas[1:]:
            decoded.append(decoded[-1] + delta)

        return decoded
```

#### 内存池管理

```python
import gc
from collections import deque

class MemoryPool:
    """内存池管理器"""

    def __init__(self, max_memory_mb=512):
        self.max_memory_mb = max_memory_mb
        self.object_pool = deque(maxlen=1000)
        self.memory_usage = 0

    def allocate_array(self, shape, dtype=np.float32):
        """分配numpy数组"""
        size_mb = np.prod(shape) * np.dtype(dtype).itemsize / 1024 / 1024

        if self.memory_usage + size_mb > self.max_memory_mb:
            self._cleanup_memory(size_mb)

        array = np.zeros(shape, dtype=dtype)
        self.object_pool.append(array)
        self.memory_usage += size_mb

        return array

    def _cleanup_memory(self, required_mb):
        """清理内存"""
        while self.object_pool and self.memory_usage + required_mb > self.max_memory_mb:
            # 删除最旧的对象
            old_array = self.object_pool.popleft()
            size_mb = old_array.nbytes / 1024 / 1024
            self.memory_usage -= size_mb
            del old_array

        # 强制垃圾回收
        gc.collect()

    def get_memory_stats(self):
        """获取内存统计"""
        return {
            'current_usage_mb': self.memory_usage,
            'max_allowed_mb': self.max_memory_mb,
            'pool_size': len(self.object_pool),
            'efficiency': self.memory_usage / self.max_memory_mb
        }
```

### 2. 计算性能优化

#### GPU加速支持

```python
import torch
import cupy as cp
import numpy as np

class GPUAccelerator:
    """GPU加速器"""

    def __init__(self):
        self.device = self._detect_device()
        self.memory_pool = {}

    def _detect_device(self):
        """检测可用的计算设备"""
        if torch.cuda.is_available():
            return 'cuda'
        elif self._has_cupy():
            return 'cupy'
        else:
            return 'cpu'

    def _has_cupy(self):
        """检查CuPy可用性"""
        try:
            import cupy
            return cupy.cuda.runtime.getDeviceCount() > 0
        except:
            return False

    def array_to_device(self, array):
        """将数组移动到最优设备"""
        if self.device == 'cuda':
            return torch.from_numpy(array).cuda()
        elif self.device == 'cupy':
            return cp.asarray(array)
        else:
            return array

    def device_to_array(self, device_array):
        """从设备取回数组"""
        if self.device == 'cuda':
            return device_array.cpu().numpy()
        elif self.device == 'cupy':
            return cp.asnumpy(device_array)
        else:
            return np.asarray(device_array)

    def matrix_multiply(self, a, b):
        """优化的矩阵乘法"""
        if self.device == 'cuda':
            return torch.mm(a, b)
        elif self.device == 'cupy':
            return cp.dot(a, b)
        else:
            return np.dot(a, b)

    def fast_fft(self, data):
        """快速傅里叶变换"""
        if self.device == 'cupy':
            return cp.fft.fft(data)
        else:
            return np.fft.fft(data)
```

#### 并行处理优化

```python
import concurrent.futures
import multiprocessing as mp
from functools import partial

class ParallelProcessor:
    """并行处理优化器"""

    def __init__(self, max_workers=None):
        self.max_workers = max_workers or mp.cpu_count()
        self.executor = concurrent.futures.ThreadPoolExecutor(max_workers=self.max_workers)

    def parallel_simulation(self, env_config, action_generators, steps=1000):
        """并行运行多个仿真"""
        futures = []

        for i, action_gen in enumerate(action_generators):
            future = self.executor.submit(
                self._run_single_simulation,
                env_config,
                action_gen,
                steps,
                f"sim_{i}"
            )
            futures.append(future)

        # 收集结果
        results = []
        for future in concurrent.futures.as_completed(futures):
            try:
                result = future.result()
                results.append(result)
            except Exception as e:
                print(f"仿真失败: {e}")

        return results

    def _run_single_simulation(self, env_config, action_generator, steps, sim_id):
        """运行单个仿真实例"""
        from frontier_env import SmallFrontierModel

        env = SmallFrontierModel(**env_config)
        obs = env.reset()

        results = {
            'simulation_id': sim_id,
            'rewards': [],
            'final_obs': None,
            'performance': {}
        }

        start_time = time.time()

        for step in range(steps):
            actions = action_generator(obs)
            obs, rewards, done, info = env.step(actions)
            results['rewards'].append(sum(rewards.values()))

        results['final_obs'] = obs
        results['performance'] = {
            'total_time': time.time() - start_time,
            'steps_per_second': steps / (time.time() - start_time)
        }

        return results

    def parallel_llm_analysis(self, data_collectors, analysis_type='comprehensive'):
        """并行LLM分析"""
        from llm_analyzer import LLMAnalyzer

        analyzer = LLMAnalyzer()

        # 准备分析任务
        analysis_tasks = [
            partial(analyzer.analyze_system_state, collector, context_window=100)
            for collector in data_collectors
        ]

        # 并行执行
        with concurrent.futures.ThreadPoolExecutor(max_workers=min(len(data_collectors), 4)) as executor:
            results = list(executor.map(lambda f: f(), analysis_tasks))

        return results

    def batch_data_processing(self, data_batches, processing_func):
        """批量数据处理"""
        with concurrent.futures.ProcessPoolExecutor(max_workers=self.max_workers) as executor:
            results = list(executor.map(processing_func, data_batches))

        return results
```

#### 向量化操作

```python
import numba as nb
import numpy as np

@nb.jit(nopython=True, parallel=True, fastmath=True)
def vectorized_temperature_analysis(temperature_data, time_window=100):
    """向量化温度分析"""
    n_cabinets, n_steps = temperature_data.shape
    results = np.zeros((n_cabinets, n_steps - time_window + 1, 3))  # mean, std, trend

    for cabinet in nb.prange(n_cabinets):
        for start in range(n_steps - time_window + 1):
            end = start + time_window
            window_data = temperature_data[cabinet, start:end]

            # 计算统计量
            results[cabinet, start, 0] = np.mean(window_data)      # 平均值
            results[cabinet, start, 1] = np.std(window_data)       # 标准差
            results[cabinet, start, 2] = np.polyfit(np.arange(time_window), window_data, 1)[0]  # 趋势

    return results

@nb.jit(nopython=True, fastmath=True)
def optimized_reward_calculation(temperatures, setpoints, valve_positions):
    """优化的奖励计算"""
    n_cabinets = temperatures.shape[0]
    rewards = np.zeros(n_cabinets)

    for i in range(n_cabinets):
        temp_penalty = np.sum(np.maximum(temperatures[i] - setpoints[i], 0))
        valve_penalty = np.var(valve_positions[i]) * 0.1  # 控制稳定性惩罚

        rewards[i] = -temp_penalty - valve_penalty

    return rewards

class VectorizedOperations:
    """向量化操作集合"""

    @staticmethod
    def batch_normalize_observations(obs_batch, obs_stats):
        """批量归一化观察值"""
        normalized = np.zeros_like(obs_batch, dtype=np.float32)

        for i in range(obs_batch.shape[0]):
            for key_idx, (key, stats) in enumerate(obs_stats.items()):
                if key in obs_batch[i]:
                    data = obs_batch[i][key]
                    normalized[i, key_idx] = (data - stats['mean']) / (stats['std'] + 1e-8)

        return normalized

    @staticmethod
    def fast_correlation_analysis(data_matrix):
        """快速相关性分析"""
        # 使用向量化操作计算相关系数矩阵
        means = np.mean(data_matrix, axis=1, keepdims=True)
        stds = np.std(data_matrix, axis=1, keepdims=True)

        normalized = (data_matrix - means) / (stds + 1e-8)
        correlation_matrix = np.dot(normalized, normalized.T) / data_matrix.shape[1]

        return correlation_matrix

    @staticmethod
    def rolling_statistics(data, window_size, stats_type='mean'):
        """滚动统计计算"""
        if stats_type == 'mean':
            return np.convolve(data, np.ones(window_size)/window_size, mode='valid')
        elif stats_type == 'std':
            means = np.convolve(data, np.ones(window_size)/window_size, mode='valid')
            squared_diff = np.convolve((data - np.mean(data))**2, np.ones(window_size)/window_size, mode='valid')
            return np.sqrt(squared_diff)
        else:
            raise ValueError(f"不支持的统计类型: {stats_type}")
```

### 3. LLM API优化

#### 智能缓存系统

```python
import hashlib
import json
from collections import OrderedDict
import time

class SmartLLMCache:
    """智能LLM缓存系统"""

    def __init__(self, max_size=1000, ttl=3600):
        self.cache = OrderedDict()
        self.max_size = max_size
        self.ttl = ttl  # 缓存生存时间（秒）

    def _generate_key(self, messages, model, temperature, max_tokens):
        """生成缓存键"""
        # 将请求参数序列化并哈希
        cache_data = {
            'messages': messages,
            'model': model,
            'temperature': temperature,
            'max_tokens': max_tokens
        }

        cache_str = json.dumps(cache_data, sort_keys=True)
        return hashlib.md5(cache_str.encode()).hexdigest()

    def get(self, messages, model, temperature, max_tokens):
        """获取缓存结果"""
        key = self._generate_key(messages, model, temperature, max_tokens)

        if key in self.cache:
            cached_item = self.cache[key]
            current_time = time.time()

            # 检查是否过期
            if current_time - cached_item['timestamp'] < self.ttl:
                # 更新访问时间（LRU）
                self.cache.move_to_end(key)
                return cached_item['response']
            else:
                # 过期删除
                del self.cache[key]

        return None

    def put(self, messages, model, temperature, max_tokens, response):
        """存储缓存结果"""
        key = self._generate_key(messages, model, temperature, max_tokens)

        # 检查缓存大小限制
        if len(self.cache) >= self.max_size:
            # 删除最旧的项目（LRU）
            self.cache.popitem(last=False)

        self.cache[key] = {
            'response': response,
            'timestamp': time.time()
        }

    def clear_expired(self):
        """清理过期缓存"""
        current_time = time.time()
        expired_keys = [
            key for key, item in self.cache.items()
            if current_time - item['timestamp'] >= self.ttl
        ]

        for key in expired_keys:
            del self.cache[key]

    def get_stats(self):
        """获取缓存统计信息"""
        total_items = len(self.cache)
        current_time = time.time()

        valid_items = sum(
            1 for item in self.cache.values()
            if current_time - item['timestamp'] < self.ttl
        )

        return {
            'total_items': total_items,
            'valid_items': valid_items,
            'hit_rate': valid_items / total_items if total_items > 0 else 0,
            'max_size': self.max_size,
            'ttl': self.ttl
        }
```

#### 请求批处理和重试

```python
import asyncio
import aiohttp
import backoff
from typing import List, Dict, Any

class LLMRequestOptimizer:
    """LLM请求优化器"""

    def __init__(self, api_key: str, model: str = "gpt-4o-mini"):
        self.api_key = api_key
        self.model = model
        self.semaphore = asyncio.Semaphore(10)  # 限制并发请求数
        self.cache = SmartLLMCache()

    @backoff.on_exception(
        backoff.expo,
        (aiohttp.ClientError, asyncio.TimeoutError),
        max_tries=3,
        max_time=30
    )
    async def call_llm_api(self, session: aiohttp.ClientSession,
                          messages: List[Dict], temperature: float = 0.3,
                          max_tokens: int = 800) -> Dict[str, Any]:
        """异步LLM API调用 with 重试机制"""

        # 检查缓存
        cached_result = self.cache.get(messages, self.model, temperature, max_tokens)
        if cached_result:
            return cached_result

        # 准备请求数据
        request_data = {
            "model": self.model,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature
        }

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        async with self.semaphore:  # 限制并发
            async with session.post(
                "https://api.openai.com/v1/chat/completions",
                json=request_data,
                headers=headers,
                timeout=aiohttp.ClientTimeout(total=60)
            ) as response:

                if response.status == 429:  # 速率限制
                    retry_after = response.headers.get('Retry-After', '60')
                    await asyncio.sleep(float(retry_after))
                    raise aiohttp.ClientError("Rate limited")

                response.raise_for_status()
                result = await response.json()

                # 缓存结果
                self.cache.put(messages, self.model, temperature, max_tokens, result)

                return result

    async def batch_process_requests(self, request_batch: List[Dict]) -> List[Dict]:
        """批量处理多个LLM请求"""

        async with aiohttp.ClientSession() as session:
            tasks = []

            for request in request_batch:
                task = self.call_llm_api(
                    session,
                    request['messages'],
                    request.get('temperature', 0.3),
                    request.get('max_tokens', 800)
                )
                tasks.append(task)

            # 并发执行所有任务
            results = await asyncio.gather(*tasks, return_exceptions=True)

            # 处理结果和异常
            processed_results = []
            for i, result in enumerate(results):
                if isinstance(result, Exception):
                    # 处理异常情况
                    processed_results.append({
                        'error': str(result),
                        'request_index': i
                    })
                else:
                    processed_results.append(result)

            return processed_results

    def optimize_request_batch(self, requests: List[Dict]) -> List[List[Dict]]:
        """优化请求批次，合并相似请求"""

        # 按模型和参数分组
        request_groups = {}

        for request in requests:
            key = (
                request.get('model', self.model),
                request.get('temperature', 0.3),
                request.get('max_tokens', 800)
            )

            if key not in request_groups:
                request_groups[key] = []

            request_groups[key].append(request)

        # 返回分组后的请求批次
        return list(request_groups.values())

class StreamingLLMProcessor:
    """流式LLM处理器"""

    def __init__(self, api_key: str):
        self.api_key = api_key

    async def stream_llm_response(self, messages: List[Dict],
                                callback=None) -> str:
        """流式处理LLM响应"""

        async with aiohttp.ClientSession() as session:
            request_data = {
                "model": "gpt-4o-mini",
                "messages": messages,
                "max_tokens": 1000,
                "temperature": 0.3,
                "stream": True  # 启用流式响应
            }

            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }

            full_response = ""

            async with session.post(
                "https://api.openai.com/v1/chat/completions",
                json=request_data,
                headers=headers
            ) as response:

                async for line in response.content:
                    line = line.decode('utf-8').strip()

                    if line.startswith('data: '):
                        data = line[6:]

                        if data == '[DONE]':
                            break

                        try:
                            chunk = json.loads(data)
                            if 'choices' in chunk and chunk['choices']:
                                delta = chunk['choices'][0].get('delta', {})
                                content = delta.get('content', '')

                                if content:
                                    full_response += content

                                    # 实时回调
                                    if callback:
                                        callback(content)

                        except json.JSONDecodeError:
                            continue

            return full_response
```

### 4. 可视化性能优化

#### 实时图表优化

```python
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import threading
import queue

class OptimizedVisualizer:
    """优化的可视化组件"""

    def __init__(self, max_points=1000, update_interval=100):
        self.max_points = max_points
        self.update_interval = update_interval
        self.data_buffer = queue.Queue(maxsize=max_points)
        self.update_thread = None
        self.is_running = False

    def start_realtime_updates(self):
        """启动实时更新线程"""
        self.is_running = True
        self.update_thread = threading.Thread(target=self._update_loop, daemon=True)
        self.update_thread.start()

    def stop_updates(self):
        """停止实时更新"""
        self.is_running = False
        if self.update_thread:
            self.update_thread.join(timeout=1.0)

    def add_data_point(self, data_point):
        """添加数据点到缓冲区"""
        try:
            self.data_buffer.put_nowait(data_point)
        except queue.Full:
            # 缓冲区满时，移除最旧的数据
            try:
                self.data_buffer.get_nowait()
                self.data_buffer.put_nowait(data_point)
            except queue.Empty:
                pass

    def _update_loop(self):
        """更新循环"""
        figure_cache = {}

        while self.is_running:
            # 批量处理数据点
            data_batch = []
            while not self.data_buffer.empty() and len(data_batch) < 10:
                try:
                    data_batch.append(self.data_buffer.get_nowait())
                except queue.Empty:
                    break

            if data_batch:
                # 更新图表缓存
                self._update_figure_cache(data_batch, figure_cache)

            time.sleep(self.update_interval / 1000.0)  # 毫秒转秒

    def _update_figure_cache(self, data_batch, figure_cache):
        """更新图表缓存"""
        # 实现图表增量更新逻辑
        pass

    def get_optimized_figure(self, chart_type='temperature'):
        """获取优化的图表"""
        if chart_type == 'temperature':
            return self._create_optimized_temperature_plot()
        elif chart_type == 'power':
            return self._create_optimized_power_plot()
        else:
            return self._create_optimized_combined_plot()

    def _create_optimized_temperature_plot(self):
        """创建优化的温度图表"""
        # 使用采样和简化来优化性能
        fig = go.Figure()

        # 配置性能优化选项
        fig.update_layout(
            showlegend=True,
            uirevision=True,  # 保持UI状态
            modebar_remove=['pan2d', 'lasso2d'],  # 移除不常用的工具
            modebar_add=['drawline', 'drawopenpath', 'eraseshape']
        )

        # 配置数据
        fig.update_traces(
            mode='lines',
            line=dict(width=2, simplify=True),  # 启用简化
            hovertemplate='<b>%{fullData.name}</b><br>' +
                         '温度: %{y:.1f}°C<br>' +
                         '时间步: %{x}<extra></extra>'
        )

        return fig

    def _create_optimized_power_plot(self):
        """创建优化的功率图表"""
        fig = make_subplots(
            rows=1, cols=2,
            subplot_titles=('总功率趋势', '功率分布'),
            column_widths=[0.7, 0.3]
        )

        # 主图表
        fig.add_trace(
            go.Scatter(
                x=[], y=[],
                mode='lines',
                name='总功率',
                line=dict(color='red', width=2)
            ),
            row=1, col=1
        )

        # 分布图
        fig.add_trace(
            go.Histogram(
                x=[],
                name='功率分布',
                marker_color='lightblue',
                opacity=0.7
            ),
            row=1, col=2
        )

        # 性能优化配置
        fig.update_layout(
            showlegend=False,
            uirevision=True,
            modebar_orientation='v'  # 垂直工具栏
        )

        return fig
```

#### WebSocket实时更新

```python
import asyncio
import websockets
import json
from threading import Thread

class WebSocketVisualizer:
    """WebSocket实时可视化"""

    def __init__(self, host='localhost', port=8765):
        self.host = host
        self.port = port
        self.connected_clients = set()
        self.data_queue = asyncio.Queue(maxsize=100)

    async def websocket_handler(self, websocket, path):
        """WebSocket连接处理器"""
        self.connected_clients.add(websocket)

        try:
            # 发送初始配置
            await websocket.send(json.dumps({
                'type': 'config',
                'data': {
                    'chart_types': ['temperature', 'power', 'control'],
                    'update_interval': 100
                }
            }))

            # 保持连接并发送更新
            while True:
                # 等待新数据
                data = await self.data_queue.get()

                # 发送给客户端
                await websocket.send(json.dumps({
                    'type': 'update',
                    'data': data,
                    'timestamp': asyncio.get_event_loop().time()
                }))

        except websockets.exceptions.ConnectionClosed:
            pass
        finally:
            self.connected_clients.remove(websocket)

    async def broadcast_data(self, data):
        """广播数据给所有连接的客户端"""
        if self.connected_clients:
            message = json.dumps({
                'type': 'broadcast',
                'data': data,
                'timestamp': asyncio.get_event_loop().time()
            })

            # 并发发送给所有客户端
            await asyncio.gather(
                *[client.send(message) for client in self.connected_clients],
                return_exceptions=True
            )

    def start_server(self):
        """启动WebSocket服务器"""
        start_server = websockets.serve(
            self.websocket_handler,
            self.host,
            self.port,
            ping_interval=30,  # 保持连接
            ping_timeout=10
        )

        print(f"WebSocket服务器启动在 ws://{self.host}:{self.port}")
        asyncio.get_event_loop().run_until_complete(start_server)
        asyncio.get_event_loop().run_forever()

    def run_in_thread(self):
        """在单独线程中运行服务器"""
        server_thread = Thread(target=self.start_server, daemon=True)
        server_thread.start()

    async def send_data_update(self, chart_data):
        """发送数据更新"""
        await self.data_queue.put(chart_data)

        # 如果队列满，清理旧数据
        if self.data_queue.full():
            # 丢弃最旧的数据
            try:
                self.data_queue.get_nowait()
            except asyncio.QueueEmpty:
                pass
```

## 📊 性能监控和调优

### 自动化性能分析

```python
class PerformanceAnalyzer:
    """性能分析器"""

    def __init__(self):
        self.baseline_metrics = {}
        self.performance_history = []

    def establish_baseline(self, test_duration=60):
        """建立性能基准"""
        print(f"建立性能基准 ({test_duration}秒)...")

        start_time = time.time()
        metrics_samples = []

        while time.time() - start_time < test_duration:
            metrics_samples.append(self._collect_current_metrics())
            time.sleep(1)

        # 计算基准指标
        self.baseline_metrics = self._calculate_baseline(metrics_samples)
        print("✅ 性能基准建立完成")

        return self.baseline_metrics

    def _collect_current_metrics(self):
        """收集当前性能指标"""
        import psutil

        process = psutil.Process()

        return {
            'cpu_percent': process.cpu_percent(),
            'memory_mb': process.memory_info().rss / 1024 / 1024,
            'threads': process.num_threads(),
            'open_files': len(process.open_files()),
            'timestamp': time.time()
        }

    def _calculate_baseline(self, metrics_samples):
        """计算基准统计"""
        if not metrics_samples:
            return {}

        # 计算各项指标的统计值
        baseline = {}
        metric_keys = ['cpu_percent', 'memory_mb', 'threads', 'open_files']

        for key in metric_keys:
            values = [sample[key] for sample in metrics_samples]
            baseline[key] = {
                'mean': np.mean(values),
                'std': np.std(values),
                'min': np.min(values),
                'max': np.max(values),
                'p95': np.percentile(values, 95)
            }

        return baseline

    def analyze_performance_impact(self, operation_func, operation_name="test"):
        """分析操作的性能影响"""
        print(f"分析 {operation_name} 的性能影响...")

        # 记录操作前状态
        before_metrics = self._collect_current_metrics()
        start_time = time.time()

        # 执行操作
        try:
            result = operation_func()
            success = True
        except Exception as e:
            result = None
            success = False
            error = str(e)

        # 记录操作后状态
        end_time = time.time()
        after_metrics = self._collect_current_metrics()

        # 计算影响
        impact = {
            'operation': operation_name,
            'duration': end_time - start_time,
            'success': success,
            'memory_delta': after_metrics['memory_mb'] - before_metrics['memory_mb'],
            'cpu_delta': after_metrics['cpu_percent'] - before_metrics['cpu_percent'],
            'result': result
        }

        if not success:
            impact['error'] = error

        self.performance_history.append(impact)

        return impact

    def generate_optimization_recommendations(self):
        """生成优化建议"""
        if not self.baseline_metrics or not self.performance_history:
            return []

        recommendations = []

        # 分析内存使用
        avg_memory = np.mean([h['memory_delta'] for h in self.performance_history])
        if avg_memory > 50:  # 内存增量大于50MB
            recommendations.append({
                'type': 'memory',
                'priority': 'high',
                'message': f"内存使用过高 (平均增量: {avg_memory:.1f}MB)，建议启用数据压缩",
                'actions': [
                    "启用DataCompressor进行数据压缩",
                    "减少历史数据保留长度",
                    "使用内存池管理大对象"
                ]
            })

        # 分析CPU使用
        high_cpu_operations = [
            h for h in self.performance_history
            if h['cpu_delta'] > self.baseline_metrics['cpu_percent']['p95']
        ]

        if high_cpu_operations:
            recommendations.append({
                'type': 'cpu',
                'priority': 'medium',
                'message': f"发现 {len(high_cpu_operations)} 个高CPU使用操作",
                'actions': [
                    "考虑使用GPU加速",
                    "启用并行处理",
                    "优化算法复杂度"
                ]
            })

        # 分析响应时间
        slow_operations = [h for h in self.performance_history if h['duration'] > 1.0]
        if slow_operations:
            recommendations.append({
                'type': 'latency',
                'priority': 'high',
                'message': f"发现 {len(slow_operations)} 个慢响应操作",
                'actions': [
                    "启用LLM响应缓存",
                    "减少API调用频率",
                    "使用更快的模型"
                ]
            })

        return recommendations
```

### 性能调优脚本

```bash
#!/bin/bash
# performance_tuning.sh

echo "=== Sustain-LC 性能调优脚本 ==="

# 1. 系统优化
echo "1. 系统优化..."
echo "   - 增加文件句柄限制"
ulimit -n 65536

echo "   - 优化内核参数"
echo "   vm.swappiness = 10" >> /etc/sysctl.conf
echo "   net.core.somaxconn = 65536" >> /etc/sysctl.conf
sysctl -p

# 2. Python优化
echo "2. Python优化..."
export PYTHONOPTIMIZE=1  # 启用优化
export PYTHONDONTWRITEBYTECODE=1  # 不生成.pyc文件

# 3. 内存优化
echo "3. 内存优化..."
echo "   - 清理系统缓存"
echo 3 > /proc/sys/vm/drop_caches

# 4. CPU优化
echo "4. CPU优化..."
echo "   - 设置CPU governor为performance"
for cpu in /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor; do
    echo performance > $cpu 2>/dev/null || true
done

# 5. 网络优化
echo "5. 网络优化..."
echo "   - 增加网络缓冲区"
echo "   net.core.rmem_max = 16777216" >> /etc/sysctl.conf
echo "   net.core.wmem_max = 16777216" >> /etc/sysctl.conf
sysctl -p

echo "性能调优完成！"
```

## 🎯 性能目标和监控

### 性能KPI定义

```python
PERFORMANCE_TARGETS = {
    'simulation_speed': {
        'target': 50,  # 步/秒
        'warning': 20,
        'critical': 10
    },
    'memory_usage': {
        'target': 512,  # MB
        'warning': 1024,
        'critical': 2048
    },
    'llm_response_time': {
        'target': 2.0,  # 秒
        'warning': 5.0,
        'critical': 10.0
    },
    'ui_response_time': {
        'target': 0.1,  # 秒
        'warning': 0.5,
        'critical': 1.0
    }
}

class PerformanceMonitor:
    """性能监控器"""

    def __init__(self, targets=PERFORMANCE_TARGETS):
        self.targets = targets
        self.alerts = []
        self.metrics_history = []

    def check_performance(self, current_metrics):
        """检查性能指标"""
        alerts = []

        for metric_name, value in current_metrics.items():
            if metric_name in self.targets:
                target_config = self.targets[metric_name]

                if value >= target_config['critical']:
                    alerts.append({
                        'level': 'critical',
                        'metric': metric_name,
                        'value': value,
                        'target': target_config['target'],
                        'message': f"{metric_name} 严重超出目标值"
                    })
                elif value >= target_config['warning']:
                    alerts.append({
                        'level': 'warning',
                        'metric': metric_name,
                        'value': value,
                        'target': target_config['target'],
                        'message': f"{metric_name} 超出警告阈值"
                    })

        self.alerts.extend(alerts)
        return alerts

    def get_performance_summary(self):
        """获取性能摘要"""
        if not self.metrics_history:
            return {}

        # 计算各项指标的统计
        summary = {}
        all_metrics = {}

        # 收集所有指标数据
        for record in self.metrics_history[-100:]:  # 最近100条记录
            for key, value in record.items():
                if key not in all_metrics:
                    all_metrics[key] = []
                all_metrics[key].append(value)

        # 计算统计值
        for metric_name, values in all_metrics.items():
            summary[metric_name] = {
                'current': values[-1],
                'mean': np.mean(values),
                'std': np.std(values),
                'min': np.min(values),
                'max': np.max(values),
                'trend': 'increasing' if values[-1] > values[0] else 'decreasing'
            }

        return summary

    def generate_performance_report(self):
        """生成性能报告"""
        summary = self.get_performance_summary()

        report = f"""
性能监控报告
{'='*50}

📊 当前性能状态:
"""

        for metric_name, stats in summary.items():
            status_icon = "✅" if stats['current'] <= self.targets.get(metric_name, {}).get('warning', float('inf')) else "⚠️"
            report += f"{status_icon} {metric_name}: {stats['current']:.2f} (目标: {self.targets.get(metric_name, {}).get('target', 'N/A')})\n"

        report += f"\n🚨 活跃告警: {len([a for a in self.alerts if a['level'] == 'critical'])} 个严重, {len([a for a in self.alerts if a['level'] == 'warning'])} 个警告\n"

        if self.alerts:
            report += "\n最近告警:\n"
            for alert in self.alerts[-5:]:  # 显示最近5个告警
                report += f"  {alert['level'].upper()}: {alert['message']} ({alert['value']:.2f})\n"

        return report
```

这个性能优化指南提供了全面的优化策略，从内存管理到计算加速，从API调用优化到可视化性能提升，帮助您将Sustain-LC LLM集成演示系统的性能发挥到极致。
