"""
Qwen LLM API Client
Simple wrapper for Qwen API calls with retry and timeout handling.
"""

import os
import time
import requests
from typing import Optional, Dict, Any
import logging

logger = logging.getLogger(__name__)

class QwenClient:
    """Qwen API client with retry and rate limiting"""

    def __init__(self,
                 api_key: Optional[str] = None,
                 base_url: str = "https://dashscope.aliyuncs.com/api/v1/services/aigc/text-generation/generation",
                 model: str = "qwen-turbo",
                 timeout: int = 30,
                 max_retries: int = 3,
                 retry_delay: float = 1.0):
        """
        Initialize Qwen client

        Args:
            api_key: API key (defaults to QWEN_API_KEY env var)
            base_url: API endpoint URL
            model: Model name
            timeout: Request timeout in seconds
            max_retries: Maximum retry attempts
            retry_delay: Delay between retries in seconds
        """
        self.api_key = api_key or os.environ.get("QWEN_API_KEY")
        if not self.api_key:
            raise ValueError("QWEN_API_KEY environment variable not set")

        self.base_url = base_url
        self.model = model
        self.timeout = timeout
        self.max_retries = max_retries
        self.retry_delay = retry_delay

        # Rate limiting
        self.last_call_time = 0
        self.min_interval = 1.0  # minimum 1 second between calls
        self.calls_this_minute = 0
        self.minute_start = time.time()
        self.max_calls_per_minute = 10  # Conservative limit to control costs

        self.session = requests.Session()
        self.session.headers.update({
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        })

    def analyze_system_state(self, data: Dict[str, Any], context: str = "") -> str:
        """
        Analyze system state using Qwen LLM

        Args:
            data: System data dictionary
            context: Additional context string

        Returns:
            Analysis result string
        """
        try:
            # Build prompt
            prompt = self._build_analysis_prompt(data, context)

            # Call API
            return self._call_api(prompt)

        except Exception as e:
            logger.error(f"Analysis failed: {e}")
            return f"Analysis failed: {str(e)}"

    def _call_api(self, prompt: str) -> str:
        """Make API call with rate limiting and retry logic"""
        current_time = time.time()

        # Reset counter every minute
        if current_time - self.minute_start >= 60:
            self.calls_this_minute = 0
            self.minute_start = current_time

        # Check rate limit
        if self.calls_this_minute >= self.max_calls_per_minute:
            wait_time = 60 - (current_time - self.minute_start)
            logger.warning(f"Rate limit exceeded. Waiting {wait_time:.1f} seconds")
            time.sleep(wait_time)
            self.calls_this_minute = 0
            self.minute_start = time.time()

        # Minimum interval between calls
        time_since_last = current_time - self.last_call_time
        if time_since_last < self.min_interval:
            time.sleep(self.min_interval - time_since_last)

        for attempt in range(self.max_retries):
            try:
                self.last_call_time = time.time()

                payload = {
                    "model": self.model,
                    "input": {
                        "messages": [
                            {
                                "role": "user",
                                "content": prompt
                            }
                        ]
                    },
                    "parameters": {
                        "max_tokens": 2000,  # Increased for detailed analysis
                        "temperature": 0.3,
                        "top_p": 0.8
                    }
                }

                logger.info(f"Sending request to Qwen API (attempt {attempt + 1})")
                response = self.session.post(
                    self.base_url,
                    json=payload,
                    timeout=self.timeout
                )

                if response.status_code == 200:
                    result = response.json()
                    content = result.get("output", {}).get("text", "")
                    self.calls_this_minute += 1  # Increment counter on success
                    logger.info(f"Qwen API call successful (calls this minute: {self.calls_this_minute}/{self.max_calls_per_minute})")
                    return content.strip()
                else:
                    logger.warning(f"Qwen API error: {response.status_code} - {response.text}")
                    if attempt < self.max_retries - 1:
                        time.sleep(self.retry_delay * (attempt + 1))
                        continue
                    return f"API Error ({response.status_code}): {response.text[:200]}"

            except requests.exceptions.Timeout:
                logger.warning(f"Qwen API timeout (attempt {attempt + 1})")
                if attempt < self.max_retries - 1:
                    time.sleep(self.retry_delay * (attempt + 1))
                    continue
                return "API Timeout: Request took too long"

            except Exception as e:
                logger.error(f"Qwen API exception: {e}")
                if attempt < self.max_retries - 1:
                    time.sleep(self.retry_delay * (attempt + 1))
                    continue
                return f"API Exception: {str(e)}"

        return "Failed to get response after all retries"

    def _build_analysis_prompt(self, data: Dict[str, Any], context: str = "") -> str:
        """Build analysis prompt from system data"""

        # Extract key metrics
        temps = data.get("temperatures", [])
        powers = data.get("powers", [])
        step = data.get("step", 0)

        if not temps:
            return "No temperature data available for analysis."

        # Handle nested temperature data (list of lists from multiple steps)
        if isinstance(temps[0], list):
            # Flatten the temperature data
            flat_temps = [t for step_temps in temps for t in step_temps]
        else:
            flat_temps = temps

        # Handle nested power data
        if powers and isinstance(powers[0], list):
            # Flatten the power data
            flat_powers = [p for step_powers in powers for p in step_powers]
        else:
            flat_powers = powers

        # Calculate statistics
        avg_temp = sum(flat_temps) / len(flat_temps) if flat_temps else 0
        max_temp = max(flat_temps) if flat_temps else 0
        min_temp = min(flat_temps) if flat_temps else 0

        avg_power = sum(flat_powers) / len(flat_powers) if flat_powers else 0
        total_power = sum(flat_powers) if flat_powers else 0

        # Build prompt
        prompt = f"""你是一个数据中心液冷系统专家，请分析以下系统运行数据并给出简洁的建议：

当前状态（第{step}步）：
- 机柜平均温度: {avg_temp:.1f}°C
- 温度范围: {min_temp:.1f}°C - {max_temp:.1f}°C
- 平均功率: {avg_power:.0f}W
- 总功率: {total_power:.0f}W

{f'额外信息: {context}' if context else ''}

请用中文回答，分析系统运行状态，指出潜在问题，并给出控制建议。回答要简洁明了。"""

        return prompt

    def analyze_with_rl_agent(self, data: Dict[str, Any], rl_agent_analysis: str = "", context: str = "") -> str:
        """Perform detailed analysis incorporating RL Agent insights"""
        try:
            # Extract key metrics
            temps = data.get("temperatures", [])
            powers = data.get("powers", [])
            step = data.get("step", 0)

            if not temps:
                return "No temperature data available for analysis."

            # Ensure temps is a list/array
            if not isinstance(temps, (list, tuple)) and hasattr(temps, '__iter__'):
                temps = list(temps)
            elif not isinstance(temps, (list, tuple)):
                temps = [temps]

            # Ensure powers is a list/array
            if not isinstance(powers, (list, tuple)) and hasattr(powers, '__iter__'):
                powers = list(powers)
            elif not isinstance(powers, (list, tuple)):
                powers = [powers]

            # Handle nested temperature data (list of lists from multiple steps)
            if temps and len(temps) > 0 and isinstance(temps[0], list):
                # Flatten the temperature data
                flat_temps = [t for step_temps in temps for t in step_temps]
            else:
                flat_temps = temps

            # Handle nested power data
            if powers and len(powers) > 0 and isinstance(powers[0], list):
                # Flatten the power data
                flat_powers = [p for step_powers in powers for p in step_powers]
            else:
                flat_powers = powers

            if not flat_temps:
                return "No valid temperature data available for analysis."

            # Calculate comprehensive statistics
            avg_temp = sum(flat_temps) / len(flat_temps) if flat_temps else 0
            max_temp = max(flat_temps) if flat_temps else 0
            min_temp = min(flat_temps) if flat_temps else 0
            temp_range = max_temp - min_temp

            avg_power = sum(flat_powers) / len(flat_powers) if flat_powers else 0
            total_power = sum(flat_powers) if flat_powers else 0

            # Analyze temperature distribution
            # Each cabinet has 3 temperature points, so we analyze per cabinet
            cabinet_count = 5  # Fixed: 5 cabinets in the data center
            high_temp_cabinets = 0

            # Check each cabinet's temperatures (assuming 3 temp points per cabinet)
            if len(flat_temps) >= 15:  # 5 cabinets * 3 temp points
                for i in range(0, 15, 3):  # Check each cabinet (3 temp points per cabinet)
                    cabinet_temps = flat_temps[i:i+3]
                    if any(t > 30 for t in cabinet_temps):  # If any temp point in cabinet > 30°C
                        high_temp_cabinets += 1

            temp_distribution = f"{high_temp_cabinets}/{cabinet_count}机柜温度偏高"

            # Build comprehensive prompt
            prompt = f"""你是一个数据中心液冷系统专家，请基于强化学习Agent的分析进行深度系统评估：

当前系统状态（第{step}步）：
- 平均温度: {avg_temp:.1f}°C
- 温度范围: {min_temp:.1f}°C - {max_temp:.1f}°C (范围: {temp_range:.1f}°C)
- 温度分布: {temp_distribution}
- 平均功率: {avg_power:.0f}W
- 总功率: {total_power:.0f}W

强化学习Agent分析: {rl_agent_analysis}

{f'额外上下文: {context}' if context else ''}

请提供深度分析：
1. 基于RL Agent建议的系统优化策略
2. 识别潜在的系统瓶颈和风险
3. 预测短期内的系统发展趋势
4. 给出具体的控制参数调整建议

请用中文回答，分析要深入、专业但易懂。"""

            return self._call_api(prompt)

        except Exception as e:
            logger.error(f"RL Agent analysis failed: {e}")
            return f"RL Agent分析失败: {str(e)}"

    def quick_system_check(self, data: Dict[str, Any]) -> str:
        """Quick system health check - minimal analysis"""
        try:
            temps = data.get("temperatures", [])
            if not temps:
                return "系统正常"

            # Ensure temps is a list/array
            if not isinstance(temps, (list, tuple)) and hasattr(temps, '__iter__'):
                temps = list(temps)
            elif not isinstance(temps, (list, tuple)):
                temps = [temps]

            # Handle nested temperature data (list of lists from multiple steps)
            if temps and len(temps) > 0 and isinstance(temps[0], list):
                # Flatten the temperature data
                flat_temps = [t for step_temps in temps for t in step_temps]
            else:
                flat_temps = temps

            if not flat_temps:
                return "系统正常"

            avg_temp = sum(flat_temps) / len(flat_temps)
            max_temp = max(flat_temps)

            # Simple health check
            if max_temp > 35:
                return "⚠️ 温度异常"
            elif avg_temp > 30:
                return "⚠️ 温度偏高"
            else:
                return "✅ 系统正常"

        except Exception as e:
            logger.error(f"Quick check failed: {e}")
            return f"检查失败: {str(e)}"

    def test_connection(self) -> bool:
        """Test API connection with a simple query"""
        try:
            result = self.analyze_system_state({"temperatures": [25.0], "powers": [1000], "step": 0})
            return not result.startswith("API")
        except Exception as e:
            logger.error(f"Connection test failed: {e}")
            return False
