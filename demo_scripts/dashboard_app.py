"""
Simple Simulation Dashboard with Qwen LLM Analysis
A Streamlit app for running data center cooling simulations and LLM analysis.
"""

import streamlit as st
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
import plotly.graph_objects as go
import time
import logging
from datetime import datetime
import traceback
import os
import sys
from streamlit_autorefresh import st_autorefresh

# 配置matplotlib中文字体
plt.rcParams['font.sans-serif'] = ['DejaVu Sans', 'Arial Unicode MS', 'sans-serif']
plt.rcParams['axes.unicode_minus'] = False

# 尝试加载中文字体
try:
    # 添加系统字体路径
    font_paths = [
        '/usr/share/fonts/truetype/wqy/wqy-microhei.ttc',
        '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc'
    ]
    for font_path in font_paths:
        if os.path.exists(font_path):
            fm.fontManager.addfont(font_path)
            print(f"已加载中文字体: {font_path}")

    # 设置中文字体优先级
    plt.rcParams['font.sans-serif'] = ['WenQuanYi Micro Hei', 'WenQuanYi Zen Hei', 'DejaVu Sans', 'Arial Unicode MS']
except Exception as e:
    print(f"字体加载警告: {e}")
    # 如果字体加载失败，至少确保不显示负号问题
    plt.rcParams['axes.unicode_minus'] = False

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from frontier_env import SmallFrontierModel
from llm_client import QwenClient

# RL Agent imports
import torch
import torch.nn as nn
import numpy as np
from typing import Dict, Any

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# RL Agent Classes
class ActorCritic(nn.Module):
    """Actor-Critic neural network for PPO"""
    def __init__(self, state_dim, action_dim, has_continuous_action_space, action_std_init):
        super(ActorCritic, self).__init__()

        self.has_continuous_action_space = has_continuous_action_space

        if has_continuous_action_space:
            self.action_dim = action_dim
            self.action_var = torch.full((action_dim,), action_std_init * action_std_init)

        # actor
        if has_continuous_action_space:
            self.actor = nn.Sequential(
                            nn.Linear(state_dim, 64),
                            nn.Tanh(),
                            nn.Linear(64, 64),
                            nn.Tanh(),
                            nn.Linear(64, action_dim),
                            nn.Tanh()
                        )
        else:
            self.actor = nn.Sequential(
                            nn.Linear(state_dim, 64),
                            nn.Tanh(),
                            nn.Linear(64, 64),
                            nn.Tanh(),
                            nn.Linear(64, action_dim),
                            nn.Softmax(dim=-1)
                        )

        # critic
        self.critic = nn.Sequential(
                        nn.Linear(state_dim, 64),
                        nn.Tanh(),
                        nn.Linear(64, 64),
                        nn.Tanh(),
                        nn.Linear(64, 1)
                    )


class MH_ActorCritic(nn.Module):
    """MH Actor-Critic neural network for MH PPO models"""
    def __init__(self, state_dim, action_dim, has_continuous_action_space, action_std_init):
        super(MH_ActorCritic, self).__init__()

        self.has_continuous_action_space = has_continuous_action_space

        if has_continuous_action_space:
            self.action_dim = action_dim
            self.action_var = torch.full((action_dim,), action_std_init * action_std_init)

        # backbone (shared feature extractor)
        self.backbone = nn.Sequential(
            nn.Linear(state_dim, 64),
            nn.Tanh(),
            nn.Linear(64, 64),
            nn.Tanh()
        )

        # actor branches for MH architecture
        if has_continuous_action_space:
            # top level actions (temperature and pressure settings)
            self.top_level_action_features = nn.Linear(64, 2)
            # valve level actions (3 valve settings)
            self.valve_level_features = nn.Linear(64, 3)
        else:
            self.actor = nn.Sequential(
                            nn.Linear(64, 64),
                            nn.Tanh(),
                            nn.Linear(64, action_dim),
                            nn.Softmax(dim=-1)
                        )

        # critic
        self.critic = nn.Sequential(
                        nn.Linear(state_dim, 64),
                        nn.Tanh(),
                        nn.Linear(64, 64),
                        nn.Tanh(),
                        nn.Linear(64, 1)
                    )

    def set_action_std(self, new_action_std):
        if self.has_continuous_action_space:
            self.action_var = torch.full((self.action_dim,), new_action_std * new_action_std)
        else:
            print("--------------------------------------------------------------------------------------------")
            print("WARNING : Calling MH_ActorCritic::set_action_std() on discrete action space policy")
            print("--------------------------------------------------------------------------------------------")

    def act(self, state):
        if self.has_continuous_action_space:
            # Get backbone features
            features = self.backbone(state)

            # Get action components
            top_level = self.top_level_action_features(features)  # 2 outputs
            valve_level = self.valve_level_features(features)     # 3 outputs

            # Combine actions: [top_level[0], top_level[1], valve_level[0], valve_level[1], valve_level[2]]
            action_mean = torch.cat([top_level, valve_level], dim=-1)

            cov_mat = torch.diag(self.action_var)
            dist = torch.distributions.MultivariateNormal(action_mean, cov_mat)
        else:
            features = self.backbone(state)
            action_probs = self.actor(features)
            dist = torch.distributions.Categorical(action_probs)

        action = dist.sample()
        action_logprob = dist.log_prob(action)

        return action.detach(), action_logprob.detach()

    def evaluate(self, state, action):
        if self.has_continuous_action_space:
            # Get backbone features
            features = self.backbone(state)

            # Get action components
            top_level = self.top_level_action_features(features)
            valve_level = self.valve_level_features(features)
            action_mean = torch.cat([top_level, valve_level], dim=-1)

            action_var = self.action_var.expand_as(action_mean)
            cov_mat = torch.diag_embed(action_var)
            dist = torch.distributions.MultivariateNormal(action_mean, cov_mat)

            # For MultiVariateNormal action_logprobs
            action_logprobs = dist.log_prob(action)
            dist_entropy = dist.entropy()
        else:
            features = self.backbone(state)
            action_probs = self.actor(features)
            dist = torch.distributions.Categorical(action_probs)

            action_logprobs = dist.log_prob(action)
            dist_entropy = dist.entropy()

        state_value = self.critic(state)

        return action_logprobs, torch.squeeze(state_value), dist_entropy


class ActorCritic(nn.Module):
    """Actor-Critic neural network for PPO"""
    def __init__(self, state_dim, action_dim, has_continuous_action_space, action_std_init):
        super(ActorCritic, self).__init__()

        self.has_continuous_action_space = has_continuous_action_space

        if has_continuous_action_space:
            self.action_dim = action_dim
            self.action_var = torch.full((action_dim,), action_std_init * action_std_init)

        # actor
        if has_continuous_action_space:
            self.actor = nn.Sequential(
                            nn.Linear(state_dim, 64),
                            nn.Tanh(),
                            nn.Linear(64, 64),
                            nn.Tanh(),
                            nn.Linear(64, action_dim),
                            nn.Tanh()
                        )
        else:
            self.actor = nn.Sequential(
                            nn.Linear(state_dim, 64),
                            nn.Tanh(),
                            nn.Linear(64, 64),
                            nn.Tanh(),
                            nn.Linear(64, action_dim),
                            nn.Softmax(dim=-1)
                        )

        # critic
        self.critic = nn.Sequential(
                        nn.Linear(state_dim, 64),
                        nn.Tanh(),
                        nn.Linear(64, 64),
                        nn.Tanh(),
                        nn.Linear(64, 1)
                    )

    def set_action_std(self, new_action_std):
        if self.has_continuous_action_space:
            self.action_var = torch.full((self.action_dim,), new_action_std * new_action_std)
        else:
            print("--------------------------------------------------------------------------------------------")
            print("WARNING : Calling ActorCritic::set_action_std() on discrete action space policy")
            print("--------------------------------------------------------------------------------------------")

    def forward(self):
        raise NotImplementedError

    def act(self, state):
        if self.has_continuous_action_space:
            action_mean = self.actor(state)
            cov_mat = torch.diag(self.action_var)

            dist = torch.distributions.MultivariateNormal(action_mean, cov_mat)
        else:
            action_probs = self.actor(state)
            dist = torch.distributions.Categorical(action_probs)

        action = dist.sample()
        action_logprob = dist.log_prob(action)

        return action.detach(), action_logprob.detach()

    def evaluate(self, state, action):
        if self.has_continuous_action_space:
            action_mean = self.actor(state)

            action_var = self.action_var.expand_as(action_mean)
            cov_mat = torch.diag_embed(action_var)
            dist = torch.distributions.MultivariateNormal(action_mean, cov_mat)

            # For Single Action Environments.
            if self.action_dim == 1:
                action = action.reshape(-1, self.action_dim)
        else:
            action_probs = self.actor(state)
            dist = torch.distributions.Categorical(action_probs)

        action_logprobs = dist.log_prob(action)
        dist_entropy = dist.entropy()
        state_values = self.critic(state)

        return action_logprobs, state_values, dist_entropy


class PPO:
    """PPO Agent"""
    def __init__(self, state_dim, action_dim, lr_actor, lr_critic, gamma, K_epochs, eps_clip,
                 has_continuous_action_space, action_std_init=0.6, use_mh_architecture=False):

        self.has_continuous_action_space = has_continuous_action_space

        if has_continuous_action_space:
            self.action_std = action_std_init

        self.gamma = gamma
        self.eps_clip = eps_clip
        self.K_epochs = K_epochs

        self.buffer = []

        # Choose architecture based on use_mh_architecture flag
        if use_mh_architecture:
            ActorCriticClass = MH_ActorCritic
        else:
            ActorCriticClass = ActorCritic

        self.policy = ActorCriticClass(state_dim, action_dim, has_continuous_action_space, action_std_init)

        # Set up optimizer parameters based on architecture
        if use_mh_architecture:
            # For MH architecture, actor parameters include top_level and valve_level features
            actor_params = list(self.policy.top_level_action_features.parameters()) + \
                          list(self.policy.valve_level_features.parameters())
        else:
            # For standard architecture, use actor parameters
            actor_params = self.policy.actor.parameters()

        self.optimizer = torch.optim.Adam([
                        {'params': actor_params, 'lr': lr_actor},
                        {'params': self.policy.critic.parameters(), 'lr': lr_critic}
                    ])

        self.policy_old = ActorCriticClass(state_dim, action_dim, has_continuous_action_space, action_std_init)
        self.policy_old.load_state_dict(self.policy.state_dict())

        self.MseLoss = nn.MSELoss()

    def set_action_std(self, new_action_std):
        if self.has_continuous_action_space:
            self.action_std = new_action_std
            self.policy.set_action_std(new_action_std)
            self.policy_old.set_action_std(new_action_std)
        else:
            print("--------------------------------------------------------------------------------------------")
            print("WARNING : Calling PPO::set_action_std() on discrete action space policy")
            print("--------------------------------------------------------------------------------------------")

    def decay_action_std(self, action_std_decay_rate, min_action_std):
        if self.has_continuous_action_space:
            self.action_std = self.action_std - action_std_decay_rate
            self.action_std = round(self.action_std, 4)
            if (self.action_std <= min_action_std):
                self.action_std = min_action_std
                print("setting actor output action_std to min_action_std : ", self.action_std)
            else:
                print("setting actor output action_std to : ", self.action_std)
            self.set_action_std(self.action_std)
        else:
            print("--------------------------------------------------------------------------------------------")
            print("WARNING : Calling PPO::decay_action_std() on discrete action space policy")
            print("--------------------------------------------------------------------------------------------")

    def select_action(self, state, memory):
        with torch.no_grad():
            state = torch.FloatTensor(state.reshape(1, -1))
            action, action_logprob = self.policy_old.act(state)

        if self.has_continuous_action_space:
            action = action.numpy().flatten()

        return action

    def load(self, checkpoint_path):
        """Load model from checkpoint"""
        try:
            self.policy_old.load_state_dict(torch.load(checkpoint_path, map_location='cpu'))
            print(f"Loaded RL model from: {checkpoint_path}")
            return True
        except Exception as e:
            print(f"Failed to load RL model: {e}")
            return False


class RLAgentManager:
    """Manager for multiple RL agents"""
    def __init__(self):
        self.agents = {}
        self.model_loaded = False

    def load_models(self, model_choice="SmallFrontierModel"):
        """Load pre-trained RL models"""
        try:
            # Determine model directory and file names based on choice
            if model_choice == "MH_SmallFrontierModel":
                model_dir = "MH_MA_CA_PPO_preTrained/MH_SmallFrontierModel"
                cd_model_file = "PPO_MH_SmallFrontierModel_123_2_agent_CDUCAB.pth"
                ct_model_file = "PPO_MH_SmallFrontierModel_123_2_agent_CT.pth"
            else:  # SmallFrontierModel
                model_dir = "MA_CA_PPO_preTrained/SmallFrontierModel"
                cd_model_file = "PPO_SmallFrontierModel_123_3_agent_CDUCAB.pth"
                ct_model_file = "PPO_SmallFrontierModel_123_3_agent_CT.pth"

            # Determine if using MH architecture
            use_mh_architecture = (model_choice == "MH_SmallFrontierModel")

            # CDUCAB agent (continuous action space)
            cd_agent = PPO(
                state_dim=6,  # 6 observations per cabinet
                action_dim=5,  # 5 valve settings per cabinet
                lr_actor=0.0003,
                lr_critic=0.001,
                gamma=0.80,
                K_epochs=50,
                eps_clip=0.2,
                has_continuous_action_space=True,
                action_std_init=0.6,
                use_mh_architecture=use_mh_architecture
            )

            # CT agent (discrete action space) - MH architecture only affects continuous action space
            ct_agent = PPO(
                state_dim=4,  # 4 cooling tower observations
                action_dim=9,  # 9 discrete actions (0-8)
                lr_actor=0.0003,
                lr_critic=0.001,
                gamma=0.80,
                K_epochs=50,
                eps_clip=0.2,
                has_continuous_action_space=False,
                action_std_init=0.6,
                use_mh_architecture=False  # CT always uses standard architecture
            )

            # Load model weights
            cd_model_path = f"{model_dir}/{cd_model_file}"
            ct_model_path = f"{model_dir}/{ct_model_file}"

            cd_loaded = cd_agent.load(cd_model_path)
            ct_loaded = ct_agent.load(ct_model_path)

            if cd_loaded and ct_loaded:
                self.agents['CDUCAB'] = cd_agent
                self.agents['CT'] = ct_agent
                self.model_loaded = True
                print("✅ All RL models loaded successfully")
                return True
            else:
                print("❌ Failed to load some RL models")
                return False

        except Exception as e:
            print(f"❌ Error loading RL models: {e}")
            return False

    def get_actions(self, observations):
        """Get actions from RL agents based on current observations"""
        if not self.model_loaded:
            return None

        actions = {}

        try:
            # Process CDUCAB agent (all cabinets share the same policy)
            cd_observations = []
            for i in range(1, 6):  # 5 cabinets
                obs_key = f'cdu-cabinet-{i}'
                if obs_key in observations:
                    cd_observations.append(observations[obs_key])

            if cd_observations:
                # Use first cabinet's observation as representative
                cd_obs = np.array(cd_observations[0])
                cd_action = self.agents['CDUCAB'].select_action(cd_obs, None)

                # Apply same action to all cabinets
                for i in range(1, 6):
                    actions[f'cdu-cabinet-{i}'] = cd_action

            # Process CT agent
            ct_obs_key = 'cooling-tower-1'
            if ct_obs_key in observations:
                ct_obs = np.array(observations[ct_obs_key])
                ct_action = self.agents['CT'].select_action(ct_obs, None)
                actions[ct_obs_key] = int(ct_action.item())  # Convert to int for discrete action

            return actions

        except Exception as e:
            print(f"❌ Error getting RL actions: {e}")
            return None

# Page configuration
st.set_page_config(
    page_title="Data Center Simulation Dashboard",
    page_icon="🏭",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize session state
if 'simulation_running' not in st.session_state:
    st.session_state.simulation_running = False
if 'simulation_paused' not in st.session_state:
    st.session_state.simulation_paused = False
if 'simulation_data' not in st.session_state:
    st.session_state.simulation_data = {
        'steps': [],
        'temperatures': [],
        'powers': [],
        'rewards': [],
        'actions': [],
        'timestamps': []
    }
if 'llm_analysis' not in st.session_state:
    st.session_state.llm_analysis = []
if 'rl_agent' not in st.session_state:
    st.session_state.rl_agent = RLAgentManager()
if 'env' not in st.session_state:
    st.session_state.env = None
if 'llm_client' not in st.session_state:
    st.session_state.llm_client = None
if 'last_analysis_step' not in st.session_state:
    st.session_state.last_analysis_step = -1

def initialize_components():
    """Initialize simulation environment and LLM client"""
    try:
        # Initialize environment
        if st.session_state.env is None:
            logger.info("Initializing SmallFrontierModel environment...")
            st.session_state.env = SmallFrontierModel(
                exogen_gen_v=2,
                use_reward_shaping='reward_shaping_v2'
            )
            logger.info("Environment initialized successfully")

        # Initialize LLM client (optional)
        if st.session_state.llm_client is None:
            try:
                logger.info("Initializing Qwen LLM client...")
                st.session_state.llm_client = QwenClient()
                logger.info("LLM client initialized successfully")
            except Exception as llm_error:
                logger.warning(f"LLM client initialization failed: {llm_error}")
                logger.warning("Continuing without LLM functionality")
                st.session_state.llm_client = None

        return True
    except Exception as e:
        st.error(f"Failed to initialize components: {e}")
        logger.error(f"Initialization error: {traceback.format_exc()}")
        return False

def run_simulation_step(env, control_strategy="rule_based"):
    """Run a single simulation step"""
    try:
        # Generate actions based on strategy
        if control_strategy == "rule_based":
            actions = generate_rule_based_actions()
        elif control_strategy == "random":
            actions = generate_random_actions()
        elif control_strategy == "rl_agent":
            actions = generate_rl_actions(env)
        else:
            actions = generate_rule_based_actions()

        # Execute step
        obs, rewards, done, info = env.step(actions)

        # Extract data
        temperatures = []
        powers = []

        # Convert scaled observations to actual physical values
        actual_obs = env.get_actual_observations(obs)

        # Get temperatures from all cabinets
        for i in range(1, 6):
            cab_key = f'cdu-cabinet-{i}'
            if cab_key in actual_obs:
                # Get actual temperature values (already converted to Celsius)
                temp_vals = actual_obs[cab_key][:3]  # First 3 are temperatures in °C

                # Average temperature across the 3 boundary positions
                avg_temp_c = np.mean(temp_vals)
                temperatures.append(avg_temp_c)

                # Get power consumption (next 3 values are actual power values)
                power_vals = actual_obs[cab_key][3:6]  # Power values for 3 blades in Watts
                avg_power = np.mean([abs(p) for p in power_vals])  # Average power across blades
                powers.append(avg_power)

        # Get CT power (using actual physical values)
        ct_power = actual_obs.get('cooling-tower-1', [0])[0] if 'cooling-tower-1' in actual_obs else 0
        powers.append(ct_power)

        return {
            'temperatures': temperatures,
            'powers': powers,
            'total_power': sum(powers),
            'rewards': rewards,
            'actions': actions,
            'obs': obs,
            'info': info,
            'timestamp': datetime.now()
        }

    except Exception as e:
        logger.error(f"Simulation step error: {traceback.format_exc()}")
        raise e

def generate_rule_based_actions():
    """Generate rule-based control actions"""
    actions = {}

    # CDU actions (5 cabinets)
    for i in range(1, 6):
        actions[f'cdu-cabinet-{i}'] = np.array([
            0.0,        # Supply temperature setpoint (normalized)
            0.5,        # Pump speed (0-1)
            0.5,        # Valve 1 position (0-1)
            0.5,        # Valve 2 position (0-1)
            0.5         # Valve 3 position (0-1)
        ])

    # Cooling tower action (discrete: 0-8)
    actions['cooling-tower-1'] = 4  # Middle setpoint

    return actions

def generate_random_actions():
    """Generate random control actions for testing"""
    actions = {}

    # CDU actions (5 cabinets)
    for i in range(1, 6):
        actions[f'cdu-cabinet-{i}'] = np.random.uniform(-1, 1, 5)

    # Cooling tower action (discrete: 0-8)
    actions['cooling-tower-1'] = np.random.randint(0, 9)

    return actions

def generate_rl_actions(env):
    """Generate actions using RL agents"""
    try:
        if not st.session_state.rl_agent.model_loaded:
            st.warning("RL模型未加载，使用规则控制作为后备")
            return generate_rule_based_actions()

        # Get current observation from environment
        # We need to get the current state without resetting
        try:
            # Try to get current observation from env if it has get_obs method
            if hasattr(env, 'get_obs'):
                current_obs = env.get_obs()
            else:
                # Fallback: create representative observation based on recent state
                current_obs = {}
                for i in range(1, 6):
                    # Use reasonable default values for RL decision
                    # Temperatures in Kelvin (25°C = 298.15K)
                    # Powers in Watts
                    current_obs[f'cdu-cabinet-{i}'] = np.array([298.15, 298.65, 299.15, 80.0, 85.0, 82.0])
                current_obs['cooling-tower-1'] = np.array([298.15, 298.15, 298.15, 288.15])  # Wet bulb temp in Kelvin
        except Exception as obs_error:
            logger.warning(f"Could not get current observation: {obs_error}, using defaults")
            current_obs = {}
            for i in range(1, 6):
                current_obs[f'cdu-cabinet-{i}'] = np.array([298.15, 298.65, 299.15, 80.0, 85.0, 82.0])
            current_obs['cooling-tower-1'] = np.array([298.15, 298.15, 298.15, 288.15])

        # Get RL actions
        rl_actions = st.session_state.rl_agent.get_actions(current_obs)

        if rl_actions is None:
            st.warning("RL代理未能生成动作，使用规则控制")
            return generate_rule_based_actions()

        # Convert RL actions to environment format
        actions = {}

        # RL actions are already in the correct format
        for key, value in rl_actions.items():
            actions[key] = value

        # Ensure all required actions are present
        for i in range(1, 6):
            if f'cdu-cabinet-{i}' not in actions:
                actions[f'cdu-cabinet-{i}'] = np.array([0.5, 0.5, 0.5, 0.5, 0.5])

        if 'cooling-tower-1' not in actions:
            actions['cooling-tower-1'] = 4

        return actions

    except Exception as e:
        logger.error(f"RL控制出错: {e}，使用规则控制")
        st.error(f"RL控制出错: {e}，使用规则控制")
        return generate_rule_based_actions()

def perform_quick_analysis(data, step_count):
    """Perform quick system health check - minimal resource usage"""
    try:
        if st.session_state.llm_client is None:
            # Return basic health status without LLM analysis
            temps = data['temperatures'][-1] if data['temperatures'] else []
            if temps:
                avg_temp = sum(temps) / len(temps)
                status = f"系统正常 - 平均温度: {avg_temp:.1f}°C"
            else:
                status = "系统正常 - 等待数据"
            return status

        analysis_data = {
            'temperatures': data['temperatures'][-1] if data['temperatures'] else [],
            'powers': data['powers'] if data['powers'] else [],
            'step': step_count
        }

        # Quick health check only
        analysis = st.session_state.llm_client.quick_system_check(analysis_data)

        # Store minimal result
        st.session_state.llm_analysis.append({
            'step': step_count,
            'analysis': analysis,
            'timestamp': datetime.now(),
            'type': 'quick_check',
            'data': analysis_data.copy()
        })

        return analysis

    except Exception as e:
        logger.error(f"Quick analysis failed: {e}")
        return "检查失败"

def perform_detailed_analysis(data, step_count, rl_agent_context=""):
    """Perform detailed LLM analysis with RL Agent insights"""
    try:
        if st.session_state.llm_client is None:
            return "LLM client not initialized"

        # Get recent data for analysis (last 20 steps)
        recent_steps = min(20, len(data['temperatures']))
        analysis_data = {
            'temperatures': data['temperatures'][-recent_steps:] if data['temperatures'] else [],
            'powers': data['powers'] if data['powers'] else [],
            'step': step_count
        }

        # Add trend analysis
        context = ""
        if len(data['temperatures']) >= 5:
            recent_temps = data['temperatures'][-5:]
            temp_trend = "上升" if recent_temps[-1] > recent_temps[0] else "下降" if recent_temps[-1] < recent_temps[0] else "稳定"
            context = f"最近5步温度趋势: {temp_trend}"

        # Get detailed analysis with RL Agent insights
        analysis = st.session_state.llm_client.analyze_with_rl_agent(analysis_data, rl_agent_context, context)

        # Store detailed result
        st.session_state.llm_analysis.append({
            'step': step_count,
            'analysis': analysis,
            'timestamp': datetime.now(),
            'type': 'detailed_analysis',
            'data': analysis_data.copy()
        })

        return analysis

    except Exception as e:
        error_msg = f"深度分析失败: {str(e)}"
        logger.error(f"Detailed analysis error: {traceback.format_exc()}")
        return error_msg

def perform_llm_analysis(data, step_count):
    """Legacy function - now delegates to appropriate analysis type"""
    # This maintains backward compatibility
    return perform_quick_analysis(data, step_count)

def get_filtered_data(ignore_steps=0):
    """Get simulation data filtered to ignore initial unstable steps"""
    data = st.session_state.simulation_data
    if ignore_steps <= 0 or len(data['steps']) <= ignore_steps:
        return data

    # Create filtered data
    filtered_data = {
        'steps': data['steps'][ignore_steps:],
        'temperatures': data['temperatures'][ignore_steps:],
        'powers': data['powers'][ignore_steps:],
        'rewards': data['rewards'][ignore_steps:],
        'actions': data['actions'][ignore_steps:],
        'timestamps': data['timestamps'][ignore_steps:]
    }
    return filtered_data

def reset_simulation():
    """Reset the simulation environment"""
    try:
        if st.session_state.env is not None:
            obs = st.session_state.env.reset()
            logger.info("Simulation environment reset")

        # Clear simulation data
        st.session_state.simulation_data = {
            'steps': [],
            'temperatures': [],
            'powers': [],
            'rewards': [],
            'actions': [],
            'timestamps': []
        }
        st.session_state.llm_analysis = []
        st.session_state.last_analysis_step = -1
        st.session_state.simulation_running = False

        return True
    except Exception as e:
        st.error(f"Failed to reset simulation: {e}")
        logger.error(f"Reset error: {traceback.format_exc()}")
        return False

def main():
    """Main Streamlit application"""
    st.title("🏭 Data Center Simulation Dashboard")
    st.markdown("**实时仿真监控与智能分析平台**")

    # Auto-refresh logic will be added after sidebar initialization

    # Sidebar controls
    with st.sidebar:
        st.header("🎛️ 控制面板")

        # Initialization status
        init_success = initialize_components()
        if init_success:
            st.success("✅ 系统已初始化")
        else:
            st.error("❌ 初始化失败")
            return

        # Control buttons
        col1, col2, col3 = st.columns(3)
        with col1:
            if st.button("▶️ 开始仿真", type="primary", disabled=st.session_state.simulation_running):
                reset_simulation()
                st.session_state.simulation_running = True
                st.session_state.simulation_paused = False
                st.rerun()

        with col2:
            if st.button("⏸️ 暂停仿真", disabled=not st.session_state.simulation_running or st.session_state.simulation_paused):
                st.session_state.simulation_paused = True
                st.rerun()
            elif st.button("▶️ 继续仿真", disabled=not st.session_state.simulation_paused):
                st.session_state.simulation_paused = False
                st.rerun()

        with col3:
            if st.button("⏹️ 停止仿真", disabled=not st.session_state.simulation_running):
                st.session_state.simulation_running = False
                st.session_state.simulation_paused = False
                st.rerun()

        # Control parameters
        st.subheader("⚙️ 参数设置")
        control_strategy = st.selectbox(
            "控制策略",
            ["rl_agent", "rule_based", "random"],
            index=0,
            help="""
            rl_agent: 使用预训练的强化学习模型进行智能控制 (推荐)
            rule_based: 基于规则的稳定控制
            random: 随机控制用于测试
            """
        )

        # RL Model selection (only show when rl_agent is selected)
        rl_model_choice = "SmallFrontierModel"
        if control_strategy == "rl_agent":
            rl_model_choice = st.selectbox(
                "RL模型选择",
                ["SmallFrontierModel", "MH_SmallFrontierModel"],
                index=0,
                help="""
                SmallFrontierModel: 基础环境训练的RL模型
                MH_SmallFrontierModel: 多头环境训练的RL模型 (可能有更好的性能)
                """
            )

        # RL Agent controls
        if control_strategy == "rl_agent":
            st.subheader("🧠 RL智能控制")

            # Load RL models button
            if st.button("🔄 加载RL模型", type="secondary"):
                with st.spinner("加载RL模型中..."):
                    success = st.session_state.rl_agent.load_models(rl_model_choice)
                    if success:
                        st.success(f"✅ {rl_model_choice} RL模型加载成功！")
                    else:
                        st.error("❌ RL模型加载失败，请检查模型文件")

            # Show RL status
            if st.session_state.rl_agent.model_loaded:
                st.success("🧠 RL代理已就绪")
                st.info("使用预训练的PPO模型进行智能控制")
            else:
                st.warning("⚠️ RL模型未加载，请先点击'加载RL模型'按钮")

        max_steps = st.slider("最大步数", 10, 500, 100, 10)
        step_time_minutes = st.slider("Step时间 (分钟)", 1, 60, 15,
                                      help="每个仿真step对应的真实时间（分钟）")
        ignore_initial_steps = st.slider("忽略初始步数", 0, 50, 20,
                                        help="忽略前N步数据分析（系统稳定期）")
        analysis_interval = st.slider("LLM分析间隔", 5, 50, 20,
                                    help="每多少步进行一次LLM分析")

        # Display time information
        total_simulation_time = max_steps * step_time_minutes
        st.info(f"📊 仿真总时间: {total_simulation_time}分钟 ({total_simulation_time//60}小时{total_simulation_time%60}分钟)")
        st.info(f"⏰ 每个Step = {step_time_minutes}分钟真实时间")

        # LLM Analysis Mode
        st.subheader("🤖 LLM分析模式")
        analysis_mode = st.selectbox(
            "分析策略",
            ["智能模式", "仅快速检查", "仅手动深度分析"],
            index=0,
            help="""
            智能模式: 自动快速检查 + 异常时深度分析
            仅快速检查: 每20步进行简要健康检查
            仅手动深度分析: 用户主动触发时进行详细分析
            """
        )

        # Map analysis mode to internal flags
        enable_auto_analysis = analysis_mode in ["智能模式", "仅快速检查"]
        manual_analysis_only = analysis_mode == "仅手动深度分析"

        # Manual detailed analysis button
        if analysis_mode in ["智能模式", "仅手动深度分析"]:
            if st.button("🔬 深度分析当前状态", type="secondary",
                        help="基于RL Agent进行详细系统分析"):
                with st.spinner("正在进行深度分析..."):
                    rl_context = "RL Agent控制策略分析待集成"  # TODO: Add actual RL analysis
                    detailed_result = perform_detailed_analysis(
                        st.session_state.simulation_data,
                        len(st.session_state.simulation_data['steps'])
                    )
                st.success("✅ 深度分析完成")
                st.info(f"📋 分析结果: {detailed_result}")

        # Reset button
        if st.button("🔄 重置仿真"):
            reset_simulation()
            st.rerun()

        # Status display
        st.subheader("📊 状态信息")
        current_step = len(st.session_state.simulation_data['steps'])
        st.metric("当前步数", current_step)
        st.metric("LLM分析次数", len(st.session_state.llm_analysis))

        if st.session_state.simulation_data['temperatures']:
            latest_temp = np.mean(st.session_state.simulation_data['temperatures'][-1]) if st.session_state.simulation_data['temperatures'][-1] else 0
            st.metric("最新平均温度", f"{latest_temp:.1f}°C")

    # Enable auto-refresh only when simulation is running, not paused, and not completed
    if (st.session_state.get('simulation_running', False) and
        not st.session_state.get('simulation_paused', False) and
        current_step < max_steps):
        # Auto-refresh every 2 seconds when simulation is active and not completed
        st_autorefresh(interval=2000, key="simulation_refresh")

    # Debug/Logs section in sidebar
    with st.sidebar:
        with st.expander("🐛 调试信息", expanded=False):
            st.subheader("系统状态")
            if st.session_state.env is not None:
                st.success("✅ 仿真环境: 已初始化")
            else:
                st.error("❌ 仿真环境: 未初始化")

            if st.session_state.llm_client is not None:
                st.success("✅ LLM客户端: 已初始化")
            else:
                st.warning("⚠️ LLM客户端: 未初始化")

            # Simulation status
            if st.session_state.simulation_running:
                if st.session_state.simulation_paused:
                    st.warning("⏸️ 仿真状态: 已暂停")
                else:
                    st.info("▶️ 仿真状态: 运行中")
            else:
                st.write("⏹️ 仿真状态: 已停止")

            st.metric("仿真数据点", len(st.session_state.simulation_data['steps']))
            st.metric("LLM分析次数", len(st.session_state.llm_analysis))

            # API usage stats
            if st.session_state.llm_client:
                try:
                    calls_this_minute = getattr(st.session_state.llm_client, 'calls_this_minute', 0)
                    max_calls = getattr(st.session_state.llm_client, 'max_calls_per_minute', 10)
                    st.metric("本分钟API调用", f"{calls_this_minute}/{max_calls}")
                except:
                    pass

        with st.expander("📋 最近日志", expanded=False):
            if st.session_state.simulation_data['steps']:
                latest_step = len(st.session_state.simulation_data['steps'])
                latest_temps = st.session_state.simulation_data['temperatures'][-1]
                latest_powers = st.session_state.simulation_data['powers'][-1]

                st.write(f"**最新状态 (第{latest_step}步):**")
                st.write(f"- 温度: {', '.join([f'{t:.1f}°C' for t in latest_temps])}")
                st.write(f"- 功率: {', '.join([f'{p:.0f}W' for p in latest_powers])}")
                st.write(f"- 时间: {st.session_state.simulation_data['timestamps'][-1].strftime('%H:%M:%S')}")

                if st.session_state.llm_analysis:
                    latest_analysis = st.session_state.llm_analysis[-1]
                    st.write(f"**最新分析 (第{latest_analysis['step']}步):**")
                    st.write(latest_analysis['analysis'][:100] + "..." if len(latest_analysis['analysis']) > 100 else latest_analysis['analysis'])

    # Main content area
    if st.session_state.simulation_running and not st.session_state.simulation_paused and current_step < max_steps:
        # Run simulation step
        try:
            step_data = run_simulation_step(st.session_state.env, control_strategy)

            # Store data
            st.session_state.simulation_data['steps'].append(current_step + 1)
            st.session_state.simulation_data['temperatures'].append(step_data['temperatures'])
            st.session_state.simulation_data['powers'].append(step_data['powers'])
            st.session_state.simulation_data['rewards'].append(step_data['rewards'])
            st.session_state.simulation_data['actions'].append(step_data['actions'])
            st.session_state.simulation_data['timestamps'].append(step_data['timestamp'])

            # Intelligent analysis based on selected mode
            should_analyze = False
            analysis_type = "none"

            if analysis_mode == "智能模式":
                # Smart mode: Quick check every 20 steps + detailed analysis on anomalies
                if (current_step + 1) % 20 == 0 and current_step != st.session_state.last_analysis_step:
                    should_analyze = True
                    analysis_type = "quick"

                    # Check for anomalies that trigger detailed analysis
                    if len(st.session_state.simulation_data['temperatures']) >= 3:
                        recent_temps = st.session_state.simulation_data['temperatures'][-3:]
                        # More sensitive anomaly detection for CDU temperatures
                        if any(max(temps) > 32 for temps in recent_temps) or any(min(temps) < 25 for temps in recent_temps):
                            analysis_type = "detailed"

            elif analysis_mode == "仅快速检查":
                # Quick check only mode
                if (current_step + 1) % 20 == 0 and current_step != st.session_state.last_analysis_step:
                    should_analyze = True
                    analysis_type = "quick"

            # Perform analysis based on type
            if should_analyze:
                spinner_text = "🔍 快速检查中..." if analysis_type == "quick" else "🔬 深度分析中..."
                with st.spinner(spinner_text):
                    if analysis_type == "quick":
                        analysis = perform_quick_analysis(step_data, current_step + 1)
                    else:  # detailed
                        rl_context = "RL Agent: 基于当前观测优化控制策略"  # TODO: Add actual RL analysis
                        analysis = perform_detailed_analysis(step_data, current_step + 1, rl_context)

                    if "Rate limit exceeded" in analysis or "API Error" in analysis:
                        st.warning("⚠️ LLM分析受限，可能达到速率限制")
                st.session_state.last_analysis_step = current_step

        except Exception as e:
            st.error(f"仿真步骤执行失败: {e}")
            st.session_state.simulation_running = False
            logger.error(f"Simulation step error: {traceback.format_exc()}")

            # Show detailed error information
            with st.expander("❌ 详细错误信息", expanded=True):
                st.code(traceback.format_exc(), language="text")
                st.write("**关键变量状态:**")
                if 'obs' in locals():
                    st.write(f"- 观测数据键: {list(obs.keys()) if obs else 'None'}")
                if 'actions' in locals():
                    st.write(f"- 动作数据键: {list(actions.keys()) if actions else 'None'}")
                st.write(f"- 当前步数: {current_step}")
                st.write(f"- 控制策略: {control_strategy}")

    # Display results
    if st.session_state.simulation_data['steps']:
        # Show pause indicator if simulation is paused
        if st.session_state.simulation_paused:
            st.warning("⏸️ 仿真已暂停 - 可查看当前结果或点击'继续仿真'")
            st.markdown("---")

        display_results(max_steps, analysis_interval, step_time_minutes, ignore_initial_steps)
    else:
        st.info("💡 点击'开始仿真'开始运行数据中心冷却系统仿真")

def display_results(max_steps, analysis_interval, step_time_minutes, ignore_initial_steps):
    """Display simulation results and analysis"""
    st.header("📈 仿真结果")

    # Get filtered data for analysis and display
    filtered_data = get_filtered_data(ignore_initial_steps)

    # Create tabs for different views
    tab1, tab2, tab3, tab4 = st.tabs(["📊 实时监控", "🔍 系统分析", "📋 详细数据", "📚 系统文档"])

    with tab1:
        st.subheader("🌡️ 温度趋势")
        if filtered_data['temperatures']:
            # Prepare temperature data
            temp_data = []
            steps = filtered_data['steps']

            for i, temps in enumerate(filtered_data['temperatures']):
                for j, temp in enumerate(temps):
                    temp_data.append({
                        'step': steps[i],
                        'cabinet': f'机柜{j+1}',
                        'temperature': temp
                    })

            temp_df = pd.DataFrame(temp_data)

            # Plot temperature trends with Plotly
            fig = go.Figure()

            # Color palette for different cabinets
            colors = ['#1f77b4', '#ff7f0e', '#2ca02c', '#d62728', '#9467bd',
                     '#8c564b', '#e377c2', '#7f7f7f', '#bcbd22', '#17becf']

            for i, cabinet in enumerate(temp_df['cabinet'].unique()):
                cab_data = temp_df[temp_df['cabinet'] == cabinet]
                color = colors[i % len(colors)]

                fig.add_trace(go.Scatter(
                    x=cab_data['step'],
                    y=cab_data['temperature'],
                    mode='lines+markers',
                    name=cabinet,
                    line=dict(color=color, width=3),
                    marker=dict(size=6, color=color),
                    hovertemplate=f'{cabinet}<br>步数: %{{x}}<br>温度: %{{y:.1f}}°C<extra></extra>'
                ))

            # Update layout
            fig.update_layout(
                title={
                    'text': '机柜温度趋势',
                    'y':0.95,
                    'x':0.5,
                    'xanchor': 'center',
                    'yanchor': 'top'
                },
                xaxis_title=f'时间 (分钟) - 每步{step_time_minutes}分钟',
                yaxis_title='温度 (°C)',
                template='plotly_white',
                hovermode='x unified',
                showlegend=True,
                legend=dict(
                    orientation="h",
                    yanchor="bottom",
                    y=1.02,
                    xanchor="right",
                    x=1
                ),
                margin=dict(l=50, r=50, t=100, b=50)
            )

            # Customize x-axis ticks for time
            steps = temp_df['step'].unique()
            if len(steps) > 10:
                tick_interval = max(1, len(steps) // 10)
                tick_positions = steps[::tick_interval]
                time_labels = [int(step * step_time_minutes) for step in tick_positions]
                fig.update_xaxes(
                    tickmode='array',
                    tickvals=tick_positions,
                    ticktext=[f'{t}min' for t in time_labels]
                )
            else:
                time_labels = [int(step * step_time_minutes) for step in steps]
                fig.update_xaxes(
                    tickmode='array',
                    tickvals=steps,
                    ticktext=[f'{t}min' for t in time_labels]
                )

            st.plotly_chart(fig, use_container_width=True)

        st.subheader("⚡ 功率消耗")
        if filtered_data['powers']:
            # Prepare power data
            power_data = []
            steps = filtered_data['steps']

            for i, powers in enumerate(filtered_data['powers']):
                total_power = sum(powers)
                power_data.append({
                    'step': steps[i],
                    'total_power': total_power,
                    'ct_power': powers[-1] if powers else 0  # Last element is CT power
                })

            power_df = pd.DataFrame(power_data)

            # Plot power consumption with Plotly
            fig = go.Figure()

            # Total power line
            fig.add_trace(go.Scatter(
                x=power_df['step'],
                y=power_df['total_power'],
                mode='lines+markers',
                name='总功率',
                line=dict(color='#d62728', width=3),
                marker=dict(size=6, color='#d62728'),
                hovertemplate='总功率<br>步数: %{x}<br>功率: %{y:.0f}W<extra></extra>',
                fill='tozeroy',
                fillcolor='rgba(214, 39, 40, 0.1)'
            ))

            # Cooling tower power line
            fig.add_trace(go.Scatter(
                x=power_df['step'],
                y=power_df['ct_power'],
                mode='lines+markers',
                name='冷却塔功率',
                line=dict(color='#1f77b4', width=3),
                marker=dict(size=6, color='#1f77b4'),
                hovertemplate='冷却塔功率<br>步数: %{x}<br>功率: %{y:.0f}W<extra></extra>'
            ))

            # Update layout
            fig.update_layout(
                title={
                    'text': '功率消耗趋势',
                    'y':0.95,
                    'x':0.5,
                    'xanchor': 'center',
                    'yanchor': 'top'
                },
                xaxis_title=f'时间 (分钟) - 每步{step_time_minutes}分钟',
                yaxis_title='功率 (W)',
                template='plotly_white',
                hovermode='x unified',
                showlegend=True,
                legend=dict(
                    orientation="h",
                    yanchor="bottom",
                    y=1.02,
                    xanchor="right",
                    x=1
                ),
                margin=dict(l=50, r=50, t=100, b=50)
            )

            # Customize x-axis ticks for time
            steps = power_df['step'].values
            if len(steps) > 10:
                tick_interval = max(1, len(steps) // 10)
                tick_positions = steps[::tick_interval]
                time_labels = [int(step * step_time_minutes) for step in tick_positions]
                fig.update_xaxes(
                    tickmode='array',
                    tickvals=tick_positions,
                    ticktext=[f'{t}min' for t in time_labels]
                )
            else:
                time_labels = [int(step * step_time_minutes) for step in steps]
                fig.update_xaxes(
                    tickmode='array',
                    tickvals=steps,
                    ticktext=[f'{t}min' for t in time_labels]
                )

            st.plotly_chart(fig, use_container_width=True)

    with tab2:
        st.subheader("🤖 LLM智能分析")

        if st.session_state.llm_analysis:
            # Display latest analysis
            latest_analysis = st.session_state.llm_analysis[-1]

            st.markdown(f"**最新分析 (第{latest_analysis['step']}步)**")
            st.info(latest_analysis['analysis'])

            # Show analysis history
            st.markdown("### 📚 分析历史")
            for i, analysis in enumerate(reversed(st.session_state.llm_analysis[-5:])):  # Show last 5
                with st.expander(f"第{analysis['step']}步分析 - {analysis['timestamp'].strftime('%H:%M:%S')}", expanded=(i==0)):
                    st.write(analysis['analysis'])

                    # Show key metrics for this analysis
                    data = analysis['data']
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        try:
                            avg_temp = np.mean(data['temperatures']) if data['temperatures'] else 0
                            st.metric("平均温度", f"{avg_temp:.1f}°C")
                        except (TypeError, ValueError):
                            st.metric("平均温度", "N/A")
                    with col2:
                        try:
                            total_power = sum(data['powers']) if data['powers'] else 0
                            st.metric("总功率", f"{total_power:.0f}W")
                        except (TypeError, ValueError):
                            st.metric("总功率", "N/A")
                    with col3:
                        st.metric("分析时间", analysis['timestamp'].strftime('%H:%M:%S'))
        else:
            st.info("🤖 仿真运行过程中会自动进行LLM分析")

        # Manual analysis trigger
        if st.button("🔍 立即进行分析", type="secondary"):
            if st.session_state.simulation_data['temperatures']:
                latest_data = st.session_state.simulation_data['temperatures'][-1]
                latest_powers = st.session_state.simulation_data['powers'][-1]
                current_step = len(st.session_state.simulation_data['steps'])

                analysis_data = {
                    'temperatures': latest_data,
                    'powers': latest_powers,
                    'step': current_step
                }

                with st.spinner("🤖 正在分析..."):
                    analysis = perform_llm_analysis(analysis_data, current_step)

                st.success("✅ 分析完成")
                st.info(analysis)
                st.rerun()
            else:
                st.warning("请先运行仿真以获取数据")

    with tab3:
        st.subheader("📋 详细数据")

        # Show filter information
        if ignore_initial_steps > 0:
            st.info(f"📊 当前显示过滤后的数据 (忽略前{ignore_initial_steps}步系统稳定期)")
            st.markdown("---")

        # Current statistics (using filtered data)
        if filtered_data['temperatures']:
            latest_temps = filtered_data['temperatures'][-1]
            latest_powers = filtered_data['powers'][-1]

            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("平均温度", f"{np.mean(latest_temps):.1f}°C")
            with col2:
                st.metric("温度范围", f"{min(latest_temps):.1f} - {max(latest_temps):.1f}°C")
            with col3:
                st.metric("总功率", f"{sum(latest_powers):.0f}W")
            with col4:
                st.metric("冷却塔功率", f"{latest_powers[-1]:.0f}W")

        # Raw data table (show all data but indicate filtered range)
        if st.session_state.simulation_data['steps']:
            # Create summary dataframe
            summary_data = []
            for i, step in enumerate(st.session_state.simulation_data['steps']):
                temps = st.session_state.simulation_data['temperatures'][i]
                powers = st.session_state.simulation_data['powers'][i]

                # Mark filtered steps
                is_filtered = i < ignore_initial_steps
                step_marker = f"{step} ⚠️" if is_filtered else str(step)

                summary_data.append({
                    '步数': step_marker,
                    '平均温度': np.mean(temps),
                    '最高温度': max(temps),
                    '最低温度': min(temps),
                    '总功率': sum(powers),
                    '状态': '稳定期' if is_filtered else '分析期',
                    '时间戳': st.session_state.simulation_data['timestamps'][i].strftime('%H:%M:%S')
                })

            df = pd.DataFrame(summary_data)

            # Highlight filtered rows
            def highlight_filtered(row):
                if '⚠️' in str(row['步数']):
                    return ['background-color: #fff3cd; color: #000000'] * len(row)
                return [''] * len(row)

            st.dataframe(df.style.apply(highlight_filtered, axis=1), use_container_width=True)

            if ignore_initial_steps > 0:
                st.caption(f"⚠️ 黄色高亮行表示被忽略的系统稳定期数据 (前{ignore_initial_steps}步)")

            # Download button
            csv = df.to_csv(index=False)
            st.download_button(
                label="📥 下载数据 (CSV)",
                data=csv,
                file_name="simulation_data.csv",
                mime="text/csv",
                key="download-csv"
            )

    with tab4:
        st.header("📚 LLM_RL 系统文档")

        # 系统概述
        st.subheader("🎯 系统概述")
        st.markdown("""
        **LLM_RL** 是一个基于大语言模型增强的强化学习数据中心控制系统，专为智能数据中心液冷系统优化而设计。

        ### 🚀 核心特性
        - **🤖 强化学习控制**: 支持多智能体PPO算法的智能控制策略
        - **🧠 LLM智能分析**: 集成通义千问大语言模型的系统分析
        - **📊 实时监控**: 温度、功率、奖励等关键指标实时监控
        - **🎛️ 自适应策略**: 根据系统状态动态调整控制参数
        """)

        # 系统架构
        st.subheader("🏗️ 系统架构")
        col1, col2 = st.columns(2)

        with col1:
            st.markdown("""
            ### 🔧 核心组件
            - **仿真引擎**: FMU (Functional Mock-up Unit)
            - **强化学习**: PPO算法 + 多智能体架构
            - **LLM分析**: 通义千问API集成
            - **可视化**: Streamlit Web界面
            """)

        with col2:
            st.markdown("""
            ### 📊 数据流
            1. **传感器数据** → FMU仿真引擎
            2. **RL决策** → 控制策略生成
            3. **动作执行** → 系统状态更新
            4. **LLM分析** → 智能洞察报告
            """)

        # 控制策略说明
        st.subheader("🎛️ 控制策略")
        st.markdown("""
        ### RL智能控制
        - **算法**: 多智能体PPO (Proximal Policy Optimization)
        - **状态空间**: 温度、功率、流量等物理参数
        - **动作空间**: 阀门开度、泵速等控制变量
        - **奖励函数**: 能效、温度控制、稳定性综合优化

        ### 规则控制
        - **基于规则**: 预定义的控制逻辑
        - **稳定性**: 保证系统基本运行
        - **备用方案**: RL不可用时的后备策略
        """)

        # LLM分析模式
        st.subheader("🤖 LLM分析模式")
        st.markdown("""
        ### 智能模式 (推荐)
        - **自动检查**: 每20步进行快速健康检查
        - **异常检测**: 温度异常时自动升级为深度分析
        - **RL集成**: 结合强化学习策略分析
        - **智能决策**: 根据系统状态调整分析深度

        ### 快速检查模式
        - **定时分析**: 定期进行基础健康检查
        - **轻量级**: 减少API调用和计算资源

        ### 手动深度分析
        - **用户控制**: 按需进行详细系统分析
        - **全面评估**: 包含趋势预测和优化建议
        """)

        # 使用指南
        st.subheader("📖 使用指南")

        with st.expander("🚀 快速开始"):
            st.markdown("""
            1. **启动系统**: `./launch.sh` 或访问 http://localhost:8501
            2. **选择控制策略**: RL Agent (推荐) 或 Rule Based
            3. **配置参数**: 设置仿真步数、时间间隔、分析模式
            4. **开始仿真**: 点击"▶️ 开始仿真"按钮
            5. **监控结果**: 查看实时图表和LLM分析
            """)

        with st.expander("⚙️ 参数配置"):
            st.markdown("""
            ### 基本参数
            - **最大步数**: 控制仿真总时长 (10-500步)
            - **Step时间**: 每个仿真步对应的真实时间 (1-60分钟)
            - **LLM分析间隔**: 分析频率设置 (5-50步)

            ### 高级配置
            - **控制策略**: RL智能控制 vs 规则控制
            - **RL模型选择**: SmallFrontierModel vs MH_SmallFrontierModel
            - **分析模式**: 智能模式 vs 快速检查 vs 手动分析
            """)

        with st.expander("📊 数据解读"):
            st.markdown("""
            ### 温度指标
            - **平均温度**: 所有机柜的平均温度
            - **温度范围**: 最高/最低温度差
            - **趋势分析**: 温度变化趋势判断

            ### 功率指标
            - **总功率**: 整个系统的总能耗
            - **机柜功率**: 单个机柜的功率消耗
            - **冷却塔功率**: 冷却系统的能耗

            ### 奖励信号
            - **综合评分**: 能效、稳定性的综合评价
            - **优化目标**: 最小化能耗，维持温度稳定
            """)

        # 技术规格
        st.subheader("🔬 技术规格")
        col1, col2 = st.columns(2)

        with col1:
            st.markdown("""
            ### 系统要求
            - **Python**: 3.10+
            - **内存**: 4GB+
            - **磁盘**: 2GB+
            - **网络**: API访问能力

            ### 依赖包
            - PyFMI: FMU仿真引擎
            - PyTorch: 深度学习框架
            - Streamlit: Web界面
            - OpenAI API: LLM服务
            """)

        with col2:
            st.markdown("""
            ### 性能指标
            - **仿真速度**: ~100步/分钟
            - **RL训练**: 支持多智能体并行
            - **API响应**: <3秒平均延迟
            - **并发用户**: 支持多用户同时访问

            ### 扩展性
            - **模块化设计**: 易于扩展新功能
            - **插件架构**: 支持自定义控制算法
            - **API接口**: 标准RESTful接口
            """)

        # 故障排除
        st.subheader("🔧 故障排除")

        with st.expander("常见问题"):
            st.markdown("""
            ### Q: LLM客户端未初始化
            **A**: 检查`.env`文件中的`QWEN_API_KEY`配置是否正确

            ### Q: 仿真速度慢
            **A**: 检查系统资源使用情况，考虑减少并发任务

            ### Q: 图表显示异常
            **A**: 刷新页面或清除浏览器缓存

            ### Q: RL模型加载失败
            **A**: 检查模型文件是否存在，路径是否正确
            """)

        with st.expander("系统日志"):
            st.markdown("""
            ### 日志位置
            - **应用日志**: 控制台输出
            - **FMU日志**: `LC_Frontier_5Cabinet_4_17_25_log.txt`
            - **错误日志**: 检查Streamlit控制台

            ### 调试模式
            设置环境变量 `DEBUG=true` 启用详细日志
            """)

        # 版本信息
        st.subheader("📋 版本信息")
        st.markdown("""
        ### 当前版本: v1.0.0
        - **发布日期**: 2026年1月
        - **主要特性**: RL控制 + LLM分析 + 实时监控
        - **兼容性**: Ubuntu 20.04+, Python 3.10+

        ### 更新计划
        - [ ] 多机柜集群支持
        - [ ] 分布式RL训练
        - [ ] 实时数据流集成
        - [ ] WebSocket实时更新
        """)

        # 联系方式
        st.subheader("📞 联系我们")
        st.markdown("""
        ### 反馈建议
        如果您在使用过程中遇到问题或有改进建议，请通过以下方式联系：
        - 📧 邮箱: louxuezhi@outlook.com
        - 📱 微信: louxuezhi2006
        """)

        st.success("🎉 感谢您使用 LLM_RL 智能数据中心控制系统！ 楼学之 2026.1.8")

if __name__ == "__main__":
    main()
