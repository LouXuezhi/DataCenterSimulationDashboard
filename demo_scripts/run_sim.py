#!/usr/bin/env python3
"""
Simulation Runner for Debugging and Validation
Command-line tool to run simulations and test LLM integration.
"""

import argparse
import json
import sys
import os
import logging
from datetime import datetime
import traceback

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from frontier_env import SmallFrontierModel
from llm_client import QwenClient

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def run_unit_test():
    """Unit test: Single reset + step"""
    logger.info("Running unit test: single step simulation")

    try:
        # Initialize environment
        env = SmallFrontierModel(exogen_gen_v=2, use_reward_shaping='reward_shaping_v2')
        logger.info("Environment initialized")

        # Reset
        obs = env.reset()
        logger.info("Environment reset successful")

        # Check observation shape
        expected_keys = [f'cdu-cabinet-{i}' for i in range(1, 6)] + ['cooling-tower-1']
        for key in expected_keys:
            if key not in obs:
                logger.error(f"Missing observation key: {key}")
                return False

        logger.info(f"Observation keys: {list(obs.keys())}")

        # Generate actions
        actions = {}
        for i in range(1, 6):
            actions[f'cdu-cabinet-{i}'] = [0.0, 0.5, 0.5, 0.5, 0.5]  # rule-based
        actions['cooling-tower-1'] = 4

        logger.info(f"Generated actions: {len(actions)} components")

        # Single step
        obs, rewards, done, info = env.step(actions)
        logger.info("Simulation step completed")

        # Check results
        temperatures = []
        powers = []

        for i in range(1, 6):
            cab_key = f'cdu-cabinet-{i}'
            if cab_key in obs:
                blade_temps = obs[cab_key][:3]
                avg_temp_c = sum(blade_temps) / len(blade_temps) - 273.15
                temperatures.append(avg_temp_c)
                powers.append(obs[cab_key][0])

        ct_power = obs.get('cooling-tower-1', [0])[0]
        powers.append(ct_power)

        logger.info(f"Temperatures: {[f'{t:.1f}°C' for t in temperatures]}")
        logger.info(f"Powers: {[f'{p:.0f}W' for p in powers]}")
        logger.info(f"Total power: {sum(powers):.0f}W")
        logger.info(f"Rewards: {rewards}")

        # Test LLM client
        logger.info("Testing LLM client...")
        llm_client = QwenClient()
        test_data = {
            'temperatures': temperatures,
            'powers': powers,
            'step': 1
        }

        analysis = llm_client.analyze_system_state(test_data)
        logger.info(f"LLM Analysis: {analysis[:200]}...")

        logger.info("✅ Unit test passed!")
        return True

    except Exception as e:
        logger.error(f"❌ Unit test failed: {e}")
        logger.error(traceback.format_exc())
        return False

def run_evaluation(steps=10, control_strategy="rule_based", enable_llm=True, save_csv=False):
    """Integration test: Run multiple steps and evaluate performance"""
    logger.info(f"Running evaluation: {steps} steps, strategy={control_strategy}, llm={enable_llm}")

    try:
        # Initialize components
        env = SmallFrontierModel(exogen_gen_v=2, use_reward_shaping='reward_shaping_v2')
        llm_client = QwenClient() if enable_llm else None

        # Reset environment
        obs = env.reset()
        logger.info("Environment reset")

        # Data collection
        results = {
            'step': [],
            'avg_temp': [],
            'max_temp': [],
            'min_temp': [],
            'total_power': [],
            'ct_power': [],
            'reward': [],
            'llm_analysis': []
        }

        for step in range(1, steps + 1):
            # Generate actions
            if control_strategy == "rule_based":
                actions = generate_rule_based_actions()
            elif control_strategy == "random":
                actions = generate_random_actions()
            else:
                actions = generate_rule_based_actions()

            # Execute step
            obs, rewards, done, info = env.step(actions)

            # Extract metrics
            temperatures = []
            powers = []

            for i in range(1, 6):
                cab_key = f'cdu-cabinet-{i}'
                if cab_key in obs:
                    blade_temps = obs[cab_key][:3]
                    avg_temp_c = sum(blade_temps) / len(blade_temps) - 273.15
                    temperatures.append(avg_temp_c)
                    powers.append(obs[cab_key][0])

            ct_power = obs.get('cooling-tower-1', [0])[0] if 'cooling-tower-1' in obs else 0
            powers.append(ct_power)

            # Store results
            results['step'].append(step)
            results['avg_temp'].append(sum(temperatures) / len(temperatures) if temperatures else 0)
            results['max_temp'].append(max(temperatures) if temperatures else 0)
            results['min_temp'].append(min(temperatures) if temperatures else 0)
            results['total_power'].append(sum(powers))
            results['ct_power'].append(ct_power)
            results['reward'].append(sum(rewards.values()) if rewards else 0)

            # LLM analysis (every 5 steps)
            analysis = None
            if enable_llm and step % 5 == 0:
                try:
                    analysis_data = {
                        'temperatures': temperatures,
                        'powers': powers,
                        'step': step
                    }
                    analysis = llm_client.analyze_system_state(analysis_data)
                    logger.info(f"Step {step} LLM analysis: {analysis[:100]}...")
                except Exception as e:
                    logger.error(f"LLM analysis failed at step {step}: {e}")
                    analysis = f"Error: {e}"

            results['llm_analysis'].append(analysis)

            # Progress logging
            if step % 10 == 0 or step == steps:
                logger.info(f"Step {step}/{steps}: "
                          ".1f"
                          ".0f"
                          ".0f"
                          ".2f")

        # Summary statistics
        logger.info("\n" + "="*60)
        logger.info("EVALUATION SUMMARY")
        logger.info("="*60)

        avg_temp_overall = sum(results['avg_temp']) / len(results['avg_temp'])
        avg_power_overall = sum(results['total_power']) / len(results['total_power'])
        total_reward = sum(results['reward'])

        logger.info(f"Overall average temperature: {avg_temp_overall:.1f}°C")
        logger.info(f"Temperature range: {min(results['min_temp']):.1f} - {max(results['max_temp']):.1f}°C")
        logger.info(f"Overall average power: {avg_power_overall:.0f}W")
        logger.info(f"Total reward: {total_reward:.2f}")
        logger.info(f"LLM analyses performed: {sum(1 for a in results['llm_analysis'] if a is not None)}")

        # Performance assessment
        temp_stability = max(results['max_temp']) - min(results['min_temp'])
        logger.info(f"Temperature stability (range): {temp_stability:.1f}°C")

        if temp_stability < 5.0:
            logger.info("✅ Temperature control: STABLE")
        elif temp_stability < 10.0:
            logger.info("⚠️ Temperature control: MODERATE")
        else:
            logger.info("❌ Temperature control: UNSTABLE")

        # Save results if requested
        if save_csv:
            import pandas as pd
            df = pd.DataFrame(results)
            filename = f"eval_results_{control_strategy}_{steps}steps_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
            df.to_csv(filename, index=False)
            logger.info(f"Results saved to {filename}")

        logger.info("✅ Evaluation completed successfully!")
        return True

    except Exception as e:
        logger.error(f"❌ Evaluation failed: {e}")
        logger.error(traceback.format_exc())
        return False

def generate_rule_based_actions():
    """Generate rule-based control actions"""
    actions = {}

    # CDU actions (5 cabinets)
    for i in range(1, 6):
        actions[f'cdu-cabinet-{i}'] = [0.0, 0.5, 0.5, 0.5, 0.5]  # [temp_setpoint, pump_speed, valve1, valve2, valve3]

    # Cooling tower action
    actions['cooling-tower-1'] = 4  # Middle setpoint

    return actions

def generate_random_actions():
    """Generate random control actions"""
    actions = {}

    # CDU actions
    for i in range(1, 6):
        actions[f'cdu-cabinet-{i}'] = list(np.random.uniform(-1, 1, 5))

    # Cooling tower action
    actions['cooling-tower-1'] = np.random.randint(0, 9)

    return actions

def test_llm_connection():
    """Test LLM client connection"""
    logger.info("Testing LLM client connection...")

    try:
        client = QwenClient()
        success = client.test_connection()

        if success:
            logger.info("✅ LLM client connection test passed")
            return True
        else:
            logger.error("❌ LLM client connection test failed")
            return False

    except Exception as e:
        logger.error(f"❌ LLM client test failed: {e}")
        return False

def main():
    parser = argparse.ArgumentParser(description="Simulation Runner for Debugging")
    parser.add_argument('--mode', choices=['unit', 'eval', 'llm-test'],
                       default='unit', help='Test mode')
    parser.add_argument('--steps', type=int, default=10,
                       help='Number of steps for evaluation mode')
    parser.add_argument('--strategy', choices=['rule_based', 'random'],
                       default='rule_based', help='Control strategy')
    parser.add_argument('--no-llm', action='store_true',
                       help='Disable LLM analysis')
    parser.add_argument('--save-csv', action='store_true',
                       help='Save evaluation results to CSV')

    args = parser.parse_args()

    logger.info(f"Starting simulation runner in {args.mode} mode")

    if args.mode == 'unit':
        success = run_unit_test()
    elif args.mode == 'eval':
        success = run_evaluation(
            steps=args.steps,
            control_strategy=args.strategy,
            enable_llm=not args.no_llm,
            save_csv=args.save_csv
        )
    elif args.mode == 'llm-test':
        success = test_llm_connection()
    else:
        logger.error("Invalid mode")
        success = False

    sys.exit(0 if success else 1)

if __name__ == "__main__":
    main()
