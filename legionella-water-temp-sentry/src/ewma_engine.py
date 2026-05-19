"""
EWMA 控制图引擎
指数加权移动平均控制图，用于检测温度漂移
"""

import numpy as np
import pandas as pd
from dataclasses import dataclass
from typing import Optional, Tuple, List


@dataclass
class EWMAResult:
    """EWMA 计算结果"""
    ewma: np.ndarray
    ucl: float  # Upper Control Limit
    lcl: float  # Lower Control Limit
    target: float
    lambda_param: float
    l_param: float
    anomaly_indices: List[int]


class EWMAChart:
    """EWMA 控制图"""

    def __init__(
        self,
        lambda_param: float = 0.2,
        l_param: float = 2.5,
        target: Optional[float] = None,
    ):
        """
        初始化 EWMA 控制图

        Args:
            lambda_param: 平滑系数 (0 < lambda <= 1)，越小对历史越敏感
            l_param: 控制限系数，控制限 = target ± L * sigma
            target: 目标值，如果为 None 则使用数据均值
        """
        if not 0 < lambda_param <= 1:
            raise ValueError("lambda must be in (0, 1]")
        if l_param <= 0:
            raise ValueError("L must be positive")

        self.lambda_param = lambda_param
        self.l_param = l_param
        self.target = target

    def compute_ewma(self, data: np.ndarray) -> Tuple[np.ndarray, float, float]:
        """
        计算 EWMA 序列

        Args:
            data: 输入时序数据 (1D array)

        Returns:
            (ewma序列, UCL, LCL)
        """
        n = len(data)
        if n == 0:
            raise ValueError("Input data is empty")

        # 确定目标值
        if self.target is None:
            target = np.mean(data)
        else:
            target = self.target

        # 计算 sigma（如果数据不足，用样本标准差）
        if n < 2:
            sigma = 1.0
        else:
            sigma = np.std(data, ddof=1)

        # EWMA 初始值 = 目标值
        ewma = np.zeros(n)
        ewma[0] = target

        # 递归计算 EWMA
        # EWMA_t = lambda * x_t + (1 - lambda) * EWMA_{t-1}
        for i in range(1, n):
            ewma[i] = self.lambda_param * data[i] + (1 - self.lambda_param) * ewma[i - 1]

        # 控制限
        # For EWMA: UCL/LCL = target ± L * sigma * sqrt(lambda / (2 - lambda))
        factor = self.l_param * sigma * np.sqrt(self.lambda_param / (2 - self.lambda_param))

        # 使用向量计算
        control_factor = self.l_param * sigma * np.sqrt(self.lambda_param / (2 - self.lambda_param))
        ucl = target + control_factor
        lcl = target - control_factor

        return ewma, ucl, lcl

    def detect_anomalies(self, data: np.ndarray) -> EWMAResult:
        """
        检测异常点

        Args:
            data: 输入时序数据

        Returns:
            EWMAResult 对象
        """
        ewma, ucl, lcl = self.compute_ewma(data)

        # 找到超出控制限的点
        anomaly_mask = (ewma > ucl) | (ewma < lcl)
        anomaly_indices = np.where(anomaly_mask)[0].tolist()

        # 确定目标值
        target = self.target if self.target is not None else np.mean(data)

        return EWMAResult(
            ewma=ewma,
            ucl=ucl,
            lcl=lcl,
            target=target,
            lambda_param=self.lambda_param,
            l_param=self.l_param,
            anomaly_indices=anomaly_indices,
        )

    def compute_ewma_batch(self, df: pd.DataFrame, sensor_col: str = "sensor_id", temp_col: str = "temperature") -> dict:
        """
        批量处理多传感器数据

        Args:
            df: 输入 DataFrame
            sensor_col: 传感器 ID 列名
            temp_col: 温度列名

        Returns:
            dict: sensor_id -> EWMAResult
        """
        results = {}

        for sensor_id in df[sensor_col].unique():
            sensor_data = df[df[sensor_col] == sensor_id][temp_col].values
            results[sensor_id] = self.detect_anomalies(sensor_data)

        return results


def main():
    """命令行测试"""
    import argparse

    parser = argparse.ArgumentParser(description="EWMA 控制图测试")
    parser.add_argument("--lambda", type=float, default=0.2, dest="lambda_param", help="平滑系数")
    parser.add_argument("--l-limit", type=float, default=2.5, dest="l_param", help="控制限系数")
    parser.add_argument("--target", type=float, default=None, help="目标值")

    args = parser.parse_args()

    # 生成测试数据
    np.random.seed(42)
    n = 100
    data = np.random.normal(loc=20, scale=1.5, size=n)

    # 注入异常
    data[50:55] = data[50:55] + 5  # 模拟温度漂移

    chart = EWMAChart(lambda_param=args.lambda_param, l_param=args.l_param, target=args.target)

    if args.target is None:
        target = np.mean(data)
    else:
        target = args.target

    print(f"参数: lambda={args.lambda_param}, L={args.l_param}, target={target:.2f}")
    print(f"数据长度: {n}")
    print(f"数据均值: {np.mean(data):.2f}, 标准差: {np.std(data):.2f}")

    result = chart.detect_anomalies(data)

    print(f"\nEWMA 结果:")
    print(f"  UCL: {result.ucl:.2f}")
    print(f"  LCL: {result.lcl:.2f}")
    print(f"  异常点数: {len(result.anomaly_indices)}")

    if result.anomaly_indices:
        print(f"  异常点索引: {result.anomaly_indices}")


if __name__ == "__main__":
    main()