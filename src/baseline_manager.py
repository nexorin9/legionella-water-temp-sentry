"""
EWMA 基线持久化管理
保存历史基线（均值、std、EWMA参数）到 JSON 文件，支持后续加载分析
"""

import json
import numpy as np
import pandas as pd
from dataclasses import dataclass, asdict
from typing import Optional, Dict, List
from datetime import datetime
from pathlib import Path


@dataclass
class BaselineRecord:
    """单条基线记录"""
    sensor_id: str
    target: float
    mean: float
    std: float
    lambda_param: float
    l_param: float
    ucl: float
    lcl: float
    record_count: int
    updated_at: str


class BaselineManager:
    """基线管理器"""

    def __init__(self, baseline_file: str = 'data/baseline.json'):
        """
        初始化基线管理器

        Args:
            baseline_file: 基线文件路径
        """
        self.baseline_file = Path(baseline_file)
        self.baselines: Dict[str, BaselineRecord] = {}
        self._load()

    def _load(self):
        """从文件加载基线"""
        if self.baseline_file.exists():
            try:
                with open(self.baseline_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    for sensor_id, record in data.get('baselines', {}).items():
                        self.baselines[sensor_id] = BaselineRecord(**record)
            except (json.JSONDecodeError, KeyError) as e:
                print(f"Warning: Failed to load baseline file: {e}")
                self.baselines = {}

    def save_baseline(
        self,
        sensor_id: str,
        target: float,
        mean: float,
        std: float,
        lambda_param: float = 0.2,
        l_param: float = 2.5,
        ucl: float = None,
        lcl: float = None,
        record_count: int = 0,
    ):
        """
        保存基线

        Args:
            sensor_id: 传感器 ID
            target: 目标温度
            mean: 历史均值
            std: 历史标准差
            lambda_param: EWMA 平滑系数
            l_param: 控制限系数
            ucl: 控制上限（如果为 None 则自动计算）
            lcl: 控制下限（如果为 None 则自动计算）
            record_count: 记录数
        """
        if ucl is None:
            ucl = target + l_param * std * np.sqrt(lambda_param / (2 - lambda_param))
        if lcl is None:
            lcl = target - l_param * std * np.sqrt(lambda_param / (2 - lambda_param))

        self.baselines[sensor_id] = BaselineRecord(
            sensor_id=sensor_id,
            target=target,
            mean=mean,
            std=std,
            lambda_param=lambda_param,
            l_param=l_param,
            ucl=ucl,
            lcl=lcl,
            record_count=record_count,
            updated_at=datetime.now().isoformat(),
        )

        self._save()

    def load_baseline(self, sensor_id: str) -> Optional[BaselineRecord]:
        """
        加载指定传感器的基线

        Args:
            sensor_id: 传感器 ID

        Returns:
            BaselineRecord 或 None
        """
        return self.baselines.get(sensor_id)

    def update_baseline(self, sensor_id: str, new_data: np.ndarray, target: float, lambda_param: float = 0.2, l_param: float = 2.5):
        """
        用新数据增量更新基线（使用指数移动平均）

        Args:
            sensor_id: 传感器 ID
            new_data: 新数据点
            target: 目标温度
            lambda_param: EWMA 平滑系数
            l_param: 控制限系数
        """
        existing = self.baselines.get(sensor_id)

        if existing is None:
            # 新传感器，使用新数据的统计
            mean = np.mean(new_data)
            std = np.std(new_data, ddof=1) if len(new_data) > 1 else 1.0
            record_count = len(new_data)
        else:
            # 增量更新：使用指数加权移动平均
            alpha = 0.3  # 更新系数
            mean = alpha * np.mean(new_data) + (1 - alpha) * existing.mean
            std = alpha * np.std(new_data, ddof=1) + (1 - alpha) * existing.std if len(new_data) > 1 else existing.std
            record_count = existing.record_count + len(new_data)

        # 计算控制限
        ucl = target + l_param * std * np.sqrt(lambda_param / (2 - lambda_param))
        lcl = target - l_param * std * np.sqrt(lambda_param / (2 - lambda_param))

        self.save_baseline(
            sensor_id=sensor_id,
            target=target,
            mean=mean,
            std=std,
            lambda_param=lambda_param,
            l_param=l_param,
            ucl=ucl,
            lcl=lcl,
            record_count=record_count,
        )

        return self.baselines[sensor_id]

    def get_all_baselines(self) -> Dict[str, BaselineRecord]:
        """获取所有基线"""
        return self.baselines.copy()

    def detect_baseline_drift(self, sensor_id: str, current_data: np.ndarray, threshold: float = 2.0) -> Dict:
        """
        检测基线漂移

        Args:
            sensor_id: 传感器 ID
            current_data: 当前数据
            threshold: 漂移阈值（以标准差为单位）

        Returns:
            dict with drift info
        """
        baseline = self.baselines.get(sensor_id)
        if baseline is None:
            return {'has_drift': False, 'reason': 'no baseline'}

        current_mean = np.mean(current_data)
        current_std = np.std(current_data, ddof=1) if len(current_data) > 1 else 0

        # 计算漂移量（以 baseline std 为单位）
        mean_drift = abs(current_mean - baseline.mean) / baseline.std if baseline.std > 0 else 0

        # 检测趋势
        if len(current_data) > 10:
            recent_mean = np.mean(current_data[-10:])
            older_mean = np.mean(current_data[:10])
            trend = recent_mean - older_mean
        else:
            trend = 0

        return {
            'has_drift': mean_drift > threshold,
            'mean_drift': round(mean_drift, 2),
            'current_mean': round(current_mean, 2),
            'baseline_mean': round(baseline.mean, 2),
            'current_std': round(current_std, 2),
            'baseline_std': round(baseline.std, 2),
            'trend': round(trend, 3),
            'threshold': threshold,
        }

    def _save(self):
        """保存到文件"""
        self.baseline_file.parent.mkdir(parents=True, exist_ok=True)

        data = {
            'updated_at': datetime.now().isoformat(),
            'baselines': {sensor_id: asdict(record) for sensor_id, record in self.baselines.items()}
        }

        with open(self.baseline_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

    def export_to_csv(self, output_path: str = 'data/baseline_export.csv'):
        """
        导出基线到 CSV

        Args:
            output_path: 输出文件路径
        """
        if not self.baselines:
            print("No baselines to export")
            return

        records = [asdict(b) for b in self.baselines.values()]
        df = pd.DataFrame(records)
        df.to_csv(output_path, index=False)
        print(f"Baseline exported to {output_path}")

    def clear(self):
        """清除所有基线"""
        self.baselines = {}
        if self.baseline_file.exists():
            self.baseline_file.unlink()


def main():
    """命令行测试"""
    import argparse

    parser = argparse.ArgumentParser(description="基线管理测试")
    parser.add_argument('--save', action='store_true', help='保存基线')
    parser.add_argument('--load', action='store_true', help='加载基线')
    parser.add_argument('--sensor', default='CW_001', help='传感器 ID')
    parser.add_argument('--export', action='store_true', help='导出基线')

    args = parser.parse_args()

    manager = BaselineManager()

    if args.save:
        # 生成模拟基线
        np.random.seed(42)
        data = np.random.normal(loc=20, scale=1.5, size=100)

        record = manager.update_baseline(
            sensor_id=args.sensor,
            new_data=data,
            target=20.0,
            lambda_param=0.2,
            l_param=2.5,
        )

        print(f"基线已保存: {record}")

    if args.load:
        baseline = manager.load_baseline(args.sensor)
        if baseline:
            print(f"基线加载: {baseline}")
        else:
            print(f"未找到传感器 {args.sensor} 的基线")

    if args.export:
        manager.export_to_csv()


if __name__ == "__main__":
    main()