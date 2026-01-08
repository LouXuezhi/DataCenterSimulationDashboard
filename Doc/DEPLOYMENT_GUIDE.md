# 部署指南

本文档提供LLM-RL数据中心仿真监控系统的完整部署指南，包括多种部署方式和环境配置。

## 📋 前置要求

### 系统要求

#### 硬件要求
- **CPU**: Intel i5 或 AMD Ryzen 5 及以上
- **内存**: 至少 8GB RAM，推荐 16GB+
- **存储**: 至少 10GB 可用空间
- **网络**: 稳定的互联网连接（用于LLM API调用）

#### 软件要求
- **操作系统**: Linux/macOS/Windows (Linux 推荐用于生产环境)
- **Python**: 3.9 - 3.11
- **容器运行时**: Docker 20.10+ (可选，用于容器化部署)

### 依赖包

#### 核心依赖
```bash
# Python包 (根据requirements.txt)
pip install torch>=2.0.0
pip install gymnasium>=0.29.0
pip install openai>=1.0.0
pip install streamlit>=1.28.0
pip install loguru>=0.7.0

# 其他依赖通过conda安装以获得更好的兼容性
# conda install -c conda-forge pyfmi plotly pandas numpy scikit-learn
```

#### 可选依赖
```bash
# 性能优化
pip install numba>=0.57.0
pip install cupy>=12.0.0  # GPU加速

# 可视化增强
pip install plotly-resampler>=0.8.0  # 大数据可视化
pip install kaleido>=0.2.1  # 静态图表导出

# 监控和日志
pip install prometheus-client>=0.17.0
pip install loguru>=0.7.0
```

## 🚀 部署方式

### 方式一：快速原型部署 (Notebook)

适合开发、测试和演示目的。

#### 1. 环境准备
```bash
# 克隆项目
git clone https://github.com/HewlettPackard/sustain-lc.git
cd sustain-lc

# 创建Conda环境
conda env create -f environment.yml
conda activate sustain-lc

# 安装额外依赖
pip install openai plotly jupyter
```

#### 2. 配置API密钥
```bash
# 设置环境变量
export OPENAI_API_KEY="your-openai-api-key-here"
export OPENAI_API_MODEL="gpt-4o-mini"  # 可选
```

#### 3. 运行演示
```bash
# 启动Jupyter
jupyter notebook

# 运行演示脚本 (参考Doc/USAGE_EXAMPLES.md创建)
python demo_scripts/basic_demo.py
```

### 方式二：完整应用部署 (Streamlit)

适合完整演示和生产环境。

#### 1. 本地部署

##### 使用pip安装
```bash
# 安装依赖
pip install -r requirements.txt

# 设置环境变量
export OPENAI_API_KEY="your-api-key"
export STREAMLIT_SERVER_PORT=8501
export STREAMLIT_SERVER_HEADLESS=true

# 运行应用
# 运行仪表盘演示 (参考Doc/USAGE_EXAMPLES.md创建dashboard_demo.py)
streamlit run demo_scripts/dashboard_demo.py
```

##### 使用Conda环境
```bash
# 创建专用环境
conda create -n sustain-lc-llm python=3.9
conda activate sustain-lc-llm

# 安装依赖
pip install -r requirements.txt

# 运行应用
streamlit run LLM_Integrated/app.py
```

#### 2. 服务器部署

##### 使用Gunicorn + Nginx
```bash
# 安装生产服务器
pip install gunicorn

# 创建启动脚本
cat > start_server.sh << 'EOF'
#!/bin/bash
export OPENAI_API_KEY="your-api-key"
export STREAMLIT_SERVER_PORT=8501
export STREAMLIT_SERVER_ADDRESS=0.0.0.0
export STREAMLIT_SERVER_HEADLESS=true

# 启动Streamlit应用
exec streamlit run app.py --server.port $STREAMLIT_SERVER_PORT
EOF

chmod +x start_server.sh

# 运行服务器
./start_server.sh
```

##### Nginx配置示例
```nginx
# /etc/nginx/sites-available/sustain-lc-llm
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://127.0.0.1:8501;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;

        # WebSocket支持 (Streamlit需要)
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";

        # 超时设置
        proxy_connect_timeout 60s;
        proxy_send_timeout 60s;
        proxy_read_timeout 60s;
    }
}
```

### 方式三：容器化部署 (Docker)

推荐用于生产环境和分发。

#### 1. 构建Docker镜像

##### Dockerfile (基础版本)
```dockerfile
FROM python:3.9-slim

# 设置工作目录
WORKDIR /app

# 安装系统依赖
RUN apt-get update && apt-get install -y \
    libgomp1 \
    libgfortran5 \
    && rm -rf /var/lib/apt/lists/*

# 复制项目文件
COPY . /app/

# 安装Python依赖
RUN pip install --no-cache-dir -r requirements.txt

# 创建数据目录
RUN mkdir -p data/models data/logs

# 设置环境变量
ENV PYTHONPATH=/app
ENV STREAMLIT_SERVER_HEADLESS=true
ENV STREAMLIT_SERVER_PORT=8501

# 暴露端口
EXPOSE 8501

# 健康检查
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8501/health || exit 1

# 启动命令
CMD ["streamlit", "run", "app.py", "--server.address", "0.0.0.0"]
```

##### Dockerfile (多阶段构建，优化镜像大小)
```dockerfile
# 第一阶段：构建依赖
FROM python:3.9-slim as builder

WORKDIR /app

# 安装构建依赖
RUN apt-get update && apt-get install -y \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# 复制依赖文件
COPY requirements.txt .

# 创建虚拟环境并安装依赖
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"
RUN pip install --no-cache-dir -r requirements.txt

# 第二阶段：运行时镜像
FROM python:3.9-slim

# 复制虚拟环境
COPY --from=builder /opt/venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# 安装运行时依赖
RUN apt-get update && apt-get install -y \
    libgomp1 \
    libgfortran5 \
    curl \
    && rm -rf /var/lib/apt/lists/*

# 设置工作目录
WORKDIR /app

# 复制应用代码
COPY . /app/

# 创建数据和演示脚本目录
RUN mkdir -p data/models data/logs demo_scripts

# 设置环境变量
ENV PYTHONPATH=/app
ENV STREAMLIT_SERVER_HEADLESS=true
ENV STREAMLIT_SERVER_PORT=8501

# 创建非root用户
RUN useradd --create-home --shell /bin/bash app \
    && chown -R app:app /app
USER app

# 暴露端口
EXPOSE 8501

# 健康检查
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8501/health || exit 1

# 启动命令
CMD ["streamlit", "run", "app.py", "--server.address", "0.0.0.0"]
```

#### 2. 构建和运行

##### 本地构建
```bash
# 构建镜像
docker build -t sustain-lc-llm-demo:latest .

# 运行容器
docker run -d \
    --name sustain-lc-demo \
    -p 8501:8501 \
    -e OPENAI_API_KEY="your-api-key" \
    -v $(pwd)/data:/app/data \
    sustain-lc-llm-demo:latest
```

##### 使用Docker Compose
```yaml
# docker-compose.yml
version: '3.8'

services:
  sustain-lc-demo:
    build: .
    ports:
      - "8501:8501"
    environment:
      - OPENAI_API_KEY=${OPENAI_API_KEY}
      - STREAMLIT_SERVER_HEADLESS=true
      - PYTHONPATH=/app
    volumes:
      - ./data:/app/data
      - ./logs:/app/logs
    restart: unless-stopped
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8501/health"]
      interval: 30s
      timeout: 10s
      retries: 3
```

```bash
# 使用Docker Compose启动
docker-compose up -d

# 查看日志
docker-compose logs -f sustain-lc-demo

# 停止服务
docker-compose down
```

### 方式四：云端部署

#### 1. AWS EC2 部署

##### 启动EC2实例
```bash
# 使用AWS CLI创建实例
aws ec2 run-instances \
    --image-id ami-0abcdef1234567890 \
    --count 1 \
    --instance-type t3.medium \
    --key-name your-key-pair \
    --security-groups sustain-lc-sg
```

##### 配置安全组
```bash
# 允许HTTP和HTTPS访问
aws ec2 authorize-security-group-ingress \
    --group-id sg-12345678 \
    --protocol tcp \
    --port 80 \
    --cidr 0.0.0.0/0

aws ec2 authorize-security-group-ingress \
    --group-id sg-12345678 \
    --protocol tcp \
    --port 443 \
    --cidr 0.0.0.0/0

# 允许SSH访问 (仅限您的IP)
aws ec2 authorize-security-group-ingress \
    --group-id sg-12345678 \
    --protocol tcp \
    --port 22 \
    --cidr your-ip/32
```

##### 配置实例
```bash
# 连接到实例
ssh -i your-key.pem ec2-user@your-instance-ip

# 更新系统
sudo yum update -y

# 安装Docker
sudo yum install -y docker
sudo systemctl start docker
sudo systemctl enable docker
sudo usermod -aG docker ec2-user

# 安装Git
sudo yum install -y git

# 克隆项目
git clone https://github.com/HewlettPackard/sustain-lc.git
cd sustain-lc

# 设置环境变量
echo "OPENAI_API_KEY=your-api-key" >> ~/.bashrc
source ~/.bashrc

# 运行Docker容器
docker run -d \
    --name sustain-lc-demo \
    -p 80:8501 \
    -e OPENAI_API_KEY="${OPENAI_API_KEY}" \
    sustain-lc-llm-demo:latest
```

#### 2. 使用AWS ECS (推荐)

##### 创建ECS集群
```bash
# 创建集群
aws ecs create-cluster --cluster-name sustain-lc-cluster

# 注册任务定义
aws ecs register-task-definition --cli-input-json file://task-definition.json
```

##### 任务定义示例 (task-definition.json)
```json
{
    "family": "sustain-lc-demo",
    "taskRoleArn": "arn:aws:iam::123456789012:role/ecsTaskExecutionRole",
    "executionRoleArn": "arn:aws:iam::123456789012:role/ecsTaskExecutionRole",
    "networkMode": "awsvpc",
    "requiresCompatibilities": ["FARGATE"],
    "cpu": "1024",
    "memory": "2048",
    "containerDefinitions": [
        {
            "name": "sustain-lc-app",
            "image": "your-registry/sustain-lc-llm-demo:latest",
            "essential": true,
            "portMappings": [
                {
                    "containerPort": 8501,
                    "hostPort": 8501,
                    "protocol": "tcp"
                }
            ],
            "environment": [
                {
                    "name": "OPENAI_API_KEY",
                    "value": "your-api-key"
                },
                {
                    "name": "STREAMLIT_SERVER_HEADLESS",
                    "value": "true"
                }
            ],
            "logConfiguration": {
                "logDriver": "awslogs",
                "options": {
                    "awslogs-group": "/ecs/sustain-lc-demo",
                    "awslogs-region": "us-east-1",
                    "awslogs-stream-prefix": "ecs"
                }
            }
        }
    ]
}
```

##### 部署服务
```bash
# 创建服务
aws ecs create-service \
    --cluster sustain-lc-cluster \
    --service-name sustain-lc-demo-service \
    --task-definition sustain-lc-demo \
    --desired-count 1 \
    --launch-type FARGATE \
    --network-configuration "awsvpcConfiguration={subnets=[subnet-12345],securityGroups=[sg-67890]}"
```

## ⚙️ 配置管理

### 环境变量配置

#### 必需的环境变量
```bash
# OpenAI API配置
OPENAI_API_KEY="your-openai-api-key"
OPENAI_API_MODEL="gpt-4o-mini"  # 可选，默认gpt-3.5-turbo

# 应用配置
STREAMLIT_SERVER_PORT=8501
STREAMLIT_SERVER_HEADLESS=true
STREAMLIT_SERVER_ADDRESS=0.0.0.0

# Python路径
PYTHONPATH=/app
```

#### 可选的环境变量
```bash
# 性能配置
MAX_WORKERS=4
MEMORY_LIMIT=2048  # MB

# 日志配置
LOG_LEVEL=INFO
LOG_FILE=/app/logs/app.log

# 缓存配置
CACHE_ENABLED=true
CACHE_SIZE=100
CACHE_TTL=3600  # 秒

# 监控配置
METRICS_ENABLED=true
METRICS_PORT=9090
```

### 配置文件

#### config.py 示例
```python
import os
from typing import Dict, Any

class Config:
    """应用配置类"""

    # 环境配置
    ENV_NAME = os.getenv("ENV_NAME", "SmallFrontierModel")
    REWARD_VERSION = int(os.getenv("REWARD_VERSION", "2"))
    EXOGEN_GEN_V = int(os.getenv("EXOGEN_GEN_V", "2"))
    RANDOM_SEED = int(os.getenv("RANDOM_SEED", "123"))

    # 模型配置
    RUN_NUM_PRETRAINED = int(os.getenv("RUN_NUM_PRETRAINED", "3"))
    DIRECTORY = os.getenv("MODEL_DIRECTORY", "MA_CA_PPO_preTrained/SmallFrontierModel/")

    # LLM配置
    OPENAI_MODEL = os.getenv("OPENAI_API_MODEL", "gpt-4o-mini")
    LLM_ANALYSIS_INTERVAL = int(os.getenv("LLM_ANALYSIS_INTERVAL", "100"))
    MAX_TOKENS = int(os.getenv("MAX_TOKENS", "800"))
    TEMPERATURE = float(os.getenv("TEMPERATURE", "0.3"))

    # 仿真配置
    MAX_STEPS = int(os.getenv("MAX_STEPS", "1000"))
    STEP_DELAY = float(os.getenv("STEP_DELAY", "0.1"))

    # 可视化配置
    VISUALIZATION_CONFIG = {
        'theme': os.getenv("VISUALIZATION_THEME", "plotly_white"),
        'height': int(os.getenv("VISUALIZATION_HEIGHT", "400")),
        'update_interval': int(os.getenv("VISUALIZATION_UPDATE_INTERVAL", "10"))
    }

    # 性能配置
    PERFORMANCE_CONFIG = {
        'max_workers': int(os.getenv("MAX_WORKERS", "4")),
        'memory_limit': int(os.getenv("MEMORY_LIMIT", "2048")),
        'cache_enabled': os.getenv("CACHE_ENABLED", "true").lower() == "true"
    }

    @classmethod
    def to_dict(cls) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            'env_config': {
                'env_name': cls.ENV_NAME,
                'reward_version': cls.REWARD_VERSION,
                'exogen_gen_v': cls.EXOGEN_GEN_V,
                'random_seed': cls.RANDOM_SEED
            },
            'model_config': {
                'run_num_pretrained': cls.RUN_NUM_PRETRAINED,
                'directory': cls.DIRECTORY
            },
            'llm_config': {
                'model': cls.OPENAI_MODEL,
                'analysis_interval': cls.LLM_ANALYSIS_INTERVAL,
                'max_tokens': cls.MAX_TOKENS,
                'temperature': cls.TEMPERATURE
            },
            'simulation_config': {
                'max_steps': cls.MAX_STEPS,
                'step_delay': cls.STEP_DELAY
            },
            'visualization_config': cls.VISUALIZATION_CONFIG,
            'performance_config': cls.PERFORMANCE_CONFIG
        }
```

## 🔍 监控和维护

### 健康检查端点

```python
# 在app.py中添加健康检查
import streamlit as st
from config import Config

def health_check():
    """系统健康检查"""
    try:
        # 检查环境
        env_status = check_environment_status()

        # 检查LLM API
        llm_status = check_llm_api_status()

        # 检查数据目录
        data_status = check_data_directories()

        overall_status = all([env_status, llm_status, data_status])

        return {
            'status': 'healthy' if overall_status else 'unhealthy',
            'timestamp': datetime.now().isoformat(),
            'checks': {
                'environment': env_status,
                'llm_api': llm_status,
                'data_directories': data_status
            },
            'version': Config.VERSION
        }
    except Exception as e:
        return {
            'status': 'error',
            'error': str(e),
            'timestamp': datetime.now().isoformat()
        }

# 添加健康检查路由 (需要额外的Web框架)
# 这里是一个简化示例
if st.query_params.get('health'):
    st.json(health_check())
    st.stop()
```

### 日志配置

```python
# logging_config.py
import logging
import logging.handlers
from pathlib import Path

def setup_logging(log_level: str = "INFO", log_file: str = "logs/app.log"):
    """设置日志配置"""

    # 创建日志目录
    log_path = Path(log_file)
    log_path.parent.mkdir(parents=True, exist_ok=True)

    # 配置根日志器
    logging.basicConfig(
        level=getattr(logging, log_level.upper()),
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            # 文件处理器 - 轮转日志
            logging.handlers.RotatingFileHandler(
                log_file,
                maxBytes=10*1024*1024,  # 10MB
                backupCount=5
            ),
            # 控制台处理器
            logging.StreamHandler()
        ]
    )

    # 设置第三方库日志级别
    logging.getLogger('openai').setLevel(logging.WARNING)
    logging.getLogger('streamlit').setLevel(logging.WARNING)
    logging.getLogger('pyfmi').setLevel(logging.INFO)

    logger = logging.getLogger(__name__)
    logger.info(f"日志系统初始化完成，级别: {log_level}")

    return logger
```

### 性能监控

```python
# metrics.py
import psutil
import time
from typing import Dict, Any
import threading

class PerformanceMonitor:
    def __init__(self):
        self.metrics = {
            'cpu_percent': [],
            'memory_percent': [],
            'disk_usage': [],
            'network_io': [],
            'api_calls': 0,
            'llm_tokens': 0
        }
        self._monitoring = False
        self._monitor_thread = None

    def start_monitoring(self, interval: float = 5.0):
        """启动性能监控"""
        self._monitoring = True
        self._monitor_thread = threading.Thread(
            target=self._monitor_loop,
            args=(interval,),
            daemon=True
        )
        self._monitor_thread.start()

    def stop_monitoring(self):
        """停止性能监控"""
        self._monitoring = False
        if self._monitor_thread:
            self._monitor_thread.join(timeout=5.0)

    def _monitor_loop(self, interval: float):
        """监控循环"""
        while self._monitoring:
            self._collect_metrics()
            time.sleep(interval)

    def _collect_metrics(self):
        """收集系统指标"""
        try:
            # CPU使用率
            self.metrics['cpu_percent'].append(psutil.cpu_percent(interval=1))

            # 内存使用率
            memory = psutil.virtual_memory()
            self.metrics['memory_percent'].append(memory.percent)

            # 磁盘使用率
            disk = psutil.disk_usage('/')
            self.metrics['disk_usage'].append(disk.percent)

            # 网络I/O (简化版本)
            net = psutil.net_io_counters()
            self.metrics['network_io'].append({
                'bytes_sent': net.bytes_sent,
                'bytes_recv': net.bytes_recv
            })

        except Exception as e:
            logger.warning(f"收集性能指标失败: {e}")

    def get_summary(self) -> Dict[str, Any]:
        """获取性能摘要"""
        return {
            'cpu_avg': sum(self.metrics['cpu_percent']) / len(self.metrics['cpu_percent']) if self.metrics['cpu_percent'] else 0,
            'memory_avg': sum(self.metrics['memory_percent']) / len(self.metrics['memory_percent']) if self.metrics['memory_percent'] else 0,
            'disk_usage': self.metrics['disk_usage'][-1] if self.metrics['disk_usage'] else 0,
            'api_calls_total': self.metrics['api_calls'],
            'llm_tokens_total': self.metrics['llm_tokens']
        }
```

## 🚨 故障排除

### 常见部署问题

#### 1. FMU文件加载失败
```
错误: Error loading FMU file: [Errno 2] No such file or directory
```
**解决方案**:
```bash
# 检查FMU文件是否存在
ls -la LC_Frontier_5Cabinet_4_17_25.fmu

# 确保文件路径正确
export FMU_PATH="$(pwd)/LC_Frontier_5Cabinet_4_17_25.fmu"
```

#### 2. OpenAI API密钥问题
```
错误: openai.error.AuthenticationError: No API key provided
```
**解决方案**:
```bash
# 设置API密钥
export OPENAI_API_KEY="sk-your-actual-api-key"

# 验证密钥
python -c "import openai; openai.api_key = '$OPENAI_API_KEY'; print('API密钥有效')"
```

#### 3. 内存不足
```
错误: MemoryError: Unable to allocate array
```
**解决方案**:
```bash
# 增加系统内存或减少仿真规模
export MAX_STEPS=500  # 减少仿真步数
export VISUALIZATION_MAX_POINTS=500  # 减少可视化数据点
```

#### 4. 端口冲突
```
错误: [Errno 48] Address already in use
```
**解决方案**:
```bash
# 查找占用端口的进程
lsof -i :8501

# 杀死进程或更换端口
export STREAMLIT_SERVER_PORT=8502
```

### 性能优化建议

#### 内存优化
- 使用数据压缩存储历史数据
- 实现数据分批处理
- 设置合理的缓存大小限制

#### 计算优化
- 启用GPU加速（如可用）
- 使用多线程处理LLM请求
- 实现请求批处理和缓存

#### 网络优化
- 使用连接池管理API请求
- 实现请求重试和超时机制
- 考虑使用本地LLM模型

## 📊 扩展部署

### 水平扩展

#### 使用负载均衡器
```nginx
# nginx.conf
upstream sustain_lc_backends {
    server localhost:8501;
    server localhost:8502;
    server localhost:8503;
}

server {
    listen 80;
    location / {
        proxy_pass http://sustain_lc_backends;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

#### Kubernetes部署
```yaml
# deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: sustain-lc-demo
spec:
  replicas: 3
  selector:
    matchLabels:
      app: sustain-lc-demo
  template:
    metadata:
      labels:
        app: sustain-lc-demo
    spec:
      containers:
      - name: sustain-lc-app
        image: your-registry/sustain-lc-llm-demo:latest
        ports:
        - containerPort: 8501
        env:
        - name: OPENAI_API_KEY
          valueFrom:
            secretKeyRef:
              name: openai-secret
              key: api-key
        resources:
          requests:
            memory: "2Gi"
            cpu: "1000m"
          limits:
            memory: "4Gi"
            cpu: "2000m"
```

### 监控和告警

#### Prometheus监控
```yaml
# prometheus.yml
scrape_configs:
  - job_name: 'sustain-lc-demo'
    static_configs:
      - targets: ['localhost:9090']
    scrape_interval: 15s
```

#### Grafana仪表盘
创建包含以下指标的仪表盘：
- 系统资源使用率 (CPU、内存、磁盘)
- API响应时间和成功率
- 用户会话统计
- 错误率和异常检测

### 备份和恢复

#### 数据备份策略
```bash
#!/bin/bash
# backup.sh

BACKUP_DIR="/app/backups"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)

# 创建备份目录
mkdir -p $BACKUP_DIR

# 备份数据目录
tar -czf $BACKUP_DIR/data_$TIMESTAMP.tar.gz data/

# 备份配置
cp config.py $BACKUP_DIR/config_$TIMESTAMP.py

# 清理旧备份 (保留7天)
find $BACKUP_DIR -name "*.tar.gz" -mtime +7 -delete
find $BACKUP_DIR -name "*.py" -mtime +7 -delete

echo "备份完成: $TIMESTAMP"
```

#### 灾难恢复
```bash
#!/bin/bash
# restore.sh

BACKUP_FILE=$1

if [ -z "$BACKUP_FILE" ]; then
    echo "用法: $0 <备份文件>"
    exit 1
fi

# 停止应用
docker stop sustain-lc-demo

# 恢复数据
tar -xzf $BACKUP_FILE -C /

# 重启应用
docker start sustain-lc-demo

echo "恢复完成"
```

## 🔒 安全考虑

### API密钥管理
- 使用环境变量而不是硬编码
- 在生产环境中使用密钥管理服务
- 定期轮换API密钥

### 网络安全
- 使用HTTPS加密传输
- 配置防火墙规则
- 实施速率限制

### 数据安全
- 加密敏感数据存储
- 实施访问控制
- 定期安全审计

### 合规性
- GDPR数据保护合规
- 记录用户同意和数据使用
- 提供数据删除功能
