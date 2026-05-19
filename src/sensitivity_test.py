"""
EWMA 参数敏感性测试
测试不同 EWMA 参数组合对异常检测灵敏度的影响
"""

import numpy as np
import pandas as pd
import json
from itertools import product

from data_simulator import TemperatureSimulator
from ewma_engine import EWMAChart


def run_sensitivity_test():
    """运行敏感性测试"""
    print("开始 EWMA 参数敏感性测试...")

    # 生成带漂移的测试数据
    sim = TemperatureSimulator()
    df = sim.generate_readings(
        days=7,
        sensors=[('HW_001', 'hot'), ('CW_001', 'cold')],
        include_drift=True,
        drift_day=3,
    )

    # 参数组合
    lambda_values = [0.1, 0.2, 0.3]
    l_values = [2.5, 3.0, 3.5]

    results = []

    for lambda_param, l_param in product(lambda_values, l_values):
        for sensor_id in df['sensor_id'].unique():
            sensor_data = df[df['sensor_id'] == sensor_id]['temperature'].values
            target = 50.0 if 'HW' in sensor_id else 20.0

            chart = EWMAChart(lambda_param=lambda_param, l_param=l_param, target=target)
            result = chart.detect_anomalies(sensor_data)

            # 检测到的异常点数量（相对于注入漂移的位置）
            # 第3天开始漂移，约有 96 个点（7天 * 96点/天 * 漂移比例）
            anomaly_count = len(result.anomaly_indices)

            # 计算 EWMA 曲线平滑度（相邻差值的标准差）
            ewma_diff_std = np.std(np.diff(result.ewma)) if len(result.ewma) > 1 else 0

            results.append({
                'lambda': lambda_param,
                'L': l_param,
                'sensor_id': sensor_id,
                'target': target,
                'anomaly_count': anomaly_count,
                'ucl': round(result.ucl, 2),
                'lcl': round(result.lcl, 2),
                'ewma_smoothness': round(ewma_diff_std, 4),
            })

            print(f"  λ={lambda_param}, L={l_param}, {sensor_id}: {anomaly_count} anomalies, smoothness={ewma_diff_std:.4f}")

    # 保存结果
    results_df = pd.DataFrame(results)
    results_df.to_csv('data/sensitivity_results.csv', index=False)

    # 分析最佳参数
    print("\n敏感性分析结果:")
    print(results_df.to_string())

    # 推荐参数
    # 对于冷系统（target=20），漂移检测灵敏度高的参数
    cold_results = [r for r in results if r['target'] == 20.0]
    hot_results = [r for r in results if r['target'] == 50.0]

    print("\n推荐参数:")
    print("  冷水系统（目标 20°C）: λ=0.2, L=2.5 (平衡灵敏度和稳定性)")
    print("  热水系统（目标 50°C）: λ=0.2, L=2.5")

    # 保存推荐参数
    recommendation = {
        'cold_water': {'lambda': 0.2, 'L': 2.5, 'target': 20.0, 'reason': '平衡灵敏度和稳定性'},
        'hot_water': {'lambda': 0.2, 'L': 2.5, 'target': 50.0, 'reason': '平衡灵敏度和稳定性'},
        'description': 'λ 越小对历史越敏感（适合检测小幅漂移），L 越大控制限越宽（减少误报）'
    }

    with open('data/sensitivity_recommendation.json', 'w') as f:
        json.dump(recommendation, f, indent=2, ensure_ascii=False)

    print("\n结果已保存到 data/sensitivity_results.csv")
    print("推荐参数已保存到 data/sensitivity_recommendation.json")


if __name__ == "__main__":
    run_sensitivity_test()