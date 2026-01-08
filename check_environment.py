#!/usr/bin/env python3
"""
LLM_RL 项目环境检查脚本
用于验证 Ubuntu Linux 部署环境是否正确配置
"""

import sys
import os
import platform
import subprocess
import importlib
import json
from pathlib import Path
from typing import Dict, List, Tuple, Optional

class EnvironmentChecker:
    def __init__(self):
        self.issues = []
        self.warnings = []
        self.successes = []
        self.project_root = Path(__file__).parent

    def log_issue(self, message: str, fix_suggestion: str = ""):
        """记录问题"""
        self.issues.append({
            'message': message,
            'fix': fix_suggestion
        })
        print(f"❌ {message}")
        if fix_suggestion:
            print(f"   💡 修复建议: {fix_suggestion}")

    def log_warning(self, message: str, fix_suggestion: str = ""):
        """记录警告"""
        self.warnings.append({
            'message': message,
            'fix': fix_suggestion
        })
        print(f"⚠️  {message}")
        if fix_suggestion:
            print(f"   💡 建议: {fix_suggestion}")

    def log_success(self, message: str):
        """记录成功"""
        self.successes.append(message)
        print(f"✅ {message}")

    def run_command(self, cmd: str, shell: bool = False) -> Tuple[bool, str, str]:
        """运行系统命令并返回结果"""
        try:
            result = subprocess.run(
                cmd if shell else cmd.split(),
                shell=shell,
                capture_output=True,
                text=True,
                timeout=30
            )
            return result.returncode == 0, result.stdout.strip(), result.stderr.strip()
        except (subprocess.TimeoutExpired, FileNotFoundError):
            return False, "", "Command failed or timed out"

    def check_os(self):
        """检查操作系统"""
        print("\n🔍 检查操作系统...")

        system = platform.system()
        if system != "Linux":
            self.log_issue(f"不支持的操作系统: {system}", "请使用 Linux 系统")
            return

        # 检查发行版
        success, stdout, stderr = self.run_command("lsb_release -is")
        if success and "Ubuntu" in stdout:
            version_success, version_stdout, _ = self.run_command("lsb_release -rs")
            if version_success:
                version = version_stdout.strip()
                version_major = int(version.split('.')[0])
                if version_major >= 20:
                    self.log_success(f"Ubuntu {version} - 支持")
                else:
                    self.log_warning(f"Ubuntu {version} - 版本较旧，建议升级到 20.04+")
            else:
                self.log_warning("无法检测 Ubuntu 版本")
        else:
            self.log_issue("未检测到 Ubuntu 系统", "请使用 Ubuntu 20.04 LTS 或更新版本")

    def check_system_resources(self):
        """检查系统资源"""
        print("\n🔍 检查系统资源...")

        # 检查内存
        success, stdout, stderr = self.run_command("free -m")
        if success:
            lines = stdout.split('\n')
            if len(lines) >= 2:
                mem_info = lines[1].split()
                total_mem = int(mem_info[0])  # KB to MB
                if total_mem < 4096:  # 4GB
                    self.log_warning(f"内存不足: {total_mem}MB", "建议至少 8GB RAM")
                else:
                    self.log_success(f"内存充足: {total_mem}MB")

        # 检查磁盘空间
        success, stdout, stderr = self.run_command("df / | tail -1")
        if success:
            parts = stdout.split()
            if len(parts) >= 4:
                available_gb = int(parts[3]) // (1024 * 1024)  # KB to GB
                if available_gb < 5:
                    self.log_issue(f"磁盘空间不足: {available_gb}GB 可用", "需要至少 10GB 可用空间")
                else:
                    self.log_success(f"磁盘空间充足: {available_gb}GB 可用")

        # 检查 CPU 核心数
        success, stdout, stderr = self.run_command("nproc")
        if success:
            cores = int(stdout.strip())
            if cores < 2:
                self.log_warning(f"CPU 核心数较少: {cores}", "建议至少 4 核心")
            else:
                self.log_success(f"CPU 核心数: {cores}")

    def check_python(self):
        """检查 Python 环境"""
        print("\n🔍 检查 Python 环境...")

        version = sys.version_info
        version_str = f"{version.major}.{version.minor}.{version.micro}"

        if version.major < 3 or (version.major == 3 and version.minor < 8):
            self.log_issue(f"Python 版本过低: {version_str}", "需要 Python 3.8+")
        else:
            self.log_success(f"Python 版本: {version_str}")

        # 检查是否在虚拟环境
        in_venv = sys.prefix != sys.base_prefix
        if in_venv:
            self.log_success("运行在虚拟环境: " + sys.prefix)
        else:
            self.log_warning("未在虚拟环境运行", "建议使用虚拟环境: python3 -m venv ~/llm_rl_env")

    def check_system_dependencies(self):
        """检查系统依赖"""
        print("\n🔍 检查系统依赖...")

        required_commands = [
            ("gcc", "GNU C 编译器"),
            ("cmake", "CMake 构建工具"),
            ("swig", "SWIG 接口生成器"),
            ("pkg-config", "包配置工具"),
            ("ldconfig", "动态库配置工具")
        ]

        for cmd, description in required_commands:
            success, _, _ = self.run_command(f"which {cmd}")
            if success:
                self.log_success(f"{description} 已安装")
            else:
                self.log_issue(f"{description} 未安装", f"sudo apt-get install {cmd}")

        # 检查关键库
        required_libs = [
            ("libgomp.so.1", "OpenMP 运行时库"),
            ("libgfortran.so.5", "Fortran 运行时库")
        ]

        for lib, description in required_libs:
            success, _, _ = self.run_command(f"ldconfig -p | grep {lib}")
            if success:
                self.log_success(f"{description} 已安装")
            else:
                self.log_warning(f"{description} 可能缺失", "检查科学计算库安装")

    def check_fmil(self):
        """检查 FMI Library"""
        print("\n🔍 检查 FMI Library (FMIL)...")

        # 检查环境变量
        fmil_home = os.environ.get('FMIL_HOME')
        if fmil_home:
            self.log_success(f"FMIL_HOME 设置: {fmil_home}")
            if os.path.exists(fmil_home):
                self.log_success("FMIL 安装目录存在")
            else:
                self.log_issue("FMIL_HOME 目录不存在", "重新安装 FMIL")
        else:
            self.log_issue("FMIL_HOME 环境变量未设置", "运行 source ~/.bashrc 或手动设置")

        # 检查库文件
        success, _, _ = self.run_command("ldconfig -p | grep fmil")
        if success:
            self.log_success("FMIL 库文件已注册")
        else:
            self.log_warning("FMIL 库文件未找到", "检查 FMIL 安装是否正确")

    def check_python_packages(self):
        """检查 Python 包"""
        print("\n🔍 检查 Python 包...")

        required_packages = [
            ("numpy", "1.24.0", "数值计算库"),
            ("torch", "2.0.0", "PyTorch 深度学习框架"),
            ("pyfmi", "2.0.0", "FMI 模型接口"),
            ("gymnasium", "0.29.0", "强化学习环境"),
            ("scipy", "1.10.0", "科学计算库"),
            ("pandas", "2.0.0", "数据处理库"),
            ("matplotlib", "3.7.0", "绘图库"),
            ("plotly", "5.17.0", "交互式图表"),
            ("streamlit", "1.28.0", "Web 应用框架"),
            ("openai", "1.0.0", "OpenAI API 客户端"),
            ("python-dotenv", "1.0.0", "环境变量管理"),
            ("loguru", "0.7.0", "日志库"),
            ("requests", "2.31.0", "HTTP 库")
        ]

        for package, min_version, description in required_packages:
            try:
                module = importlib.import_module(package)
                version = getattr(module, '__version__', 'unknown')
                self.log_success(f"{description}: {package} {version}")
            except ImportError:
                self.log_issue(f"{description} 未安装: {package}", f"pip install {package}>={min_version}")

    def check_fmu_files(self):
        """检查 FMU 文件"""
        print("\n🔍 检查 FMU 文件...")

        fmu_files = list(self.project_root.glob("*.fmu"))
        if fmu_files:
            for fmu_file in fmu_files:
                file_size = fmu_file.stat().st_size / (1024 * 1024)  # MB
                self.log_success(f"找到 FMU 文件: {fmu_file.name} ({file_size:.1f}MB)")

                # 检查文件权限
                if oct(fmu_file.stat().st_mode)[-3:] == "644":
                    self.log_success("FMU 文件权限正确")
                else:
                    self.log_warning("FMU 文件权限可能有问题", f"chmod 644 {fmu_file.name}")
        else:
            self.log_warning("未找到 FMU 文件", "将使用模拟模式运行")

        # 检查 CSV 数据文件
        csv_files = list(self.project_root.glob("*.csv"))
        if csv_files:
            for csv_file in csv_files:
                file_size = csv_file.stat().st_size / (1024 * 1024)  # MB
                self.log_success(f"找到数据文件: {csv_file.name} ({file_size:.1f}MB)")
        else:
            self.log_issue("未找到 CSV 数据文件", "确保 input_04-07-24.csv 存在")

    def test_fmu_loading(self):
        """测试 FMU 加载"""
        print("\n🔍 测试 FMU 加载...")

        try:
            import pyfmi as fmi

            fmu_path = self.project_root / "LC_Frontier_5Cabinet_4_17_25.fmu"
            if fmu_path.exists():
                try:
                    model = fmi.load_fmu(str(fmu_path), kind='CS', log_level=0)
                    self.log_success("FMU 加载成功 - 将使用真实仿真")
                    model.__del__()  # 清理
                except Exception as e:
                    self.log_warning(f"FMU 加载失败: {str(e)}", "将使用模拟模式")
            else:
                self.log_warning("FMU 文件不存在", "将使用模拟模式")

        except ImportError:
            self.log_issue("PyFMI 未安装", "pip install pyfmi")

    def check_network(self):
        """检查网络连接"""
        print("\n🔍 检查网络连接...")

        # 测试基本网络连接
        success, _, _ = self.run_command("ping -c 1 8.8.8.8")
        if success:
            self.log_success("网络连接正常")
        else:
            self.log_issue("网络连接失败", "检查网络配置")

        # 测试 PyPI 连接
        success, _, _ = self.run_command("curl -I --connect-timeout 5 https://pypi.org/")
        if success:
            self.log_success("PyPI 连接正常")
        else:
            self.log_warning("PyPI 连接受限", "可能需要配置代理或使用国内镜像")

        # 测试 Qwen API 连接
        success, _, _ = self.run_command("curl -I --connect-timeout 5 https://dashscope.aliyuncs.com/")
        if success:
            self.log_success("Qwen API 连接正常")
        else:
            self.log_warning("Qwen API 连接受限", "检查防火墙或代理设置")

    def check_configuration(self):
        """检查配置文件"""
        print("\n🔍 检查配置文件...")

        # 检查 .env 文件
        env_file = self.project_root / ".env"
        if env_file.exists():
            self.log_success("环境配置文件存在")

            # 检查关键配置
            with open(env_file, 'r') as f:
                content = f.read()

            required_keys = ['QWEN_API_KEY', 'STREAMLIT_SERVER_PORT']
            for key in required_keys:
                if key in content:
                    # 检查是否已配置（非空且不是占位符）
                    lines = content.split('\n')
                    for line in lines:
                        if line.startswith(key + '='):
                            value = line.split('=', 1)[1].strip()
                            if value and not value.startswith('your-'):
                                self.log_success(f"{key} 已配置")
                            else:
                                self.log_warning(f"{key} 未配置或使用默认值")
                            break
                else:
                    self.log_warning(f"缺少配置项: {key}")
        else:
            self.log_issue("环境配置文件不存在", "复制 env.example 到 .env 并配置")

        # 检查日志目录
        log_dir = self.project_root / "logs"
        if log_dir.exists():
            self.log_success("日志目录存在")
        else:
            self.log_warning("日志目录不存在", "mkdir -p logs")

    def check_performance(self):
        """检查性能相关配置"""
        print("\n🔍 检查性能配置...")

        # 检查虚拟内存
        success, stdout, stderr = self.run_command("sysctl vm.swappiness")
        if success:
            swappiness = int(stdout.split('=')[1])
            if swappiness > 60:
                self.log_warning(f"交换倾向较高: {swappiness}", "考虑降低 swappiness 以提高性能")
            else:
                self.log_success(f"交换配置合理: {swappiness}")

        # 检查 CPU 频率调节器
        success, stdout, stderr = self.run_command("cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor")
        if success:
            governor = stdout.strip()
            if governor == "performance":
                self.log_success("CPU 频率调节器: 性能模式")
            else:
                self.log_warning(f"CPU 频率调节器: {governor}", "考虑设置为 performance 模式")

    def generate_report(self):
        """生成检查报告"""
        print("\n" + "="*60)
        print("📊 环境检查报告")
        print("="*60)

        print(f"\n✅ 通过检查: {len(self.successes)}")
        print(f"⚠️  警告: {len(self.warnings)}")
        print(f"❌ 问题: {len(self.issues)}")

        if self.issues:
            print("\n🔧 需要修复的问题:")
            for i, issue in enumerate(self.issues, 1):
                print(f"{i}. {issue['message']}")
                if issue['fix']:
                    print(f"   修复: {issue['fix']}")

        if self.warnings:
            print("\n💡 建议改进:")
            for i, warning in enumerate(self.warnings, 1):
                print(f"{i}. {warning['message']}")
                if warning['fix']:
                    print(f"   建议: {warning['fix']}")

        # 总体评估
        if len(self.issues) == 0:
            if len(self.warnings) == 0:
                print("\n🎉 环境配置完美！可以开始部署。")
            else:
                print("\n👍 环境基本就绪，建议处理警告项。")
        else:
            print("\n⚠️  请先修复关键问题再继续部署。")

        return len(self.issues) == 0

    def run_all_checks(self):
        """运行所有检查"""
        print("🚀 开始环境检查...")
        print(f"项目目录: {self.project_root}")

        try:
            self.check_os()
            self.check_system_resources()
            self.check_python()
            self.check_system_dependencies()
            self.check_fmil()
            self.check_python_packages()
            self.check_fmu_files()
            self.test_fmu_loading()
            self.check_network()
            self.check_configuration()
            self.check_performance()

            return self.generate_report()

        except Exception as e:
            print(f"\n❌ 检查过程中发生错误: {str(e)}")
            return False


def main():
    """主函数"""
    checker = EnvironmentChecker()
    success = checker.run_all_checks()

    # 保存详细报告
    report = {
        'timestamp': str(os.times()),
        'issues': checker.issues,
        'warnings': checker.warnings,
        'successes': checker.successes,
        'overall_status': 'pass' if success else 'fail'
    }

    with open('environment_check_report.json', 'w') as f:
        json.dump(report, f, indent=2, ensure_ascii=False)

    print("
📄 详细报告已保存到: environment_check_report.json"    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
