"""
数据适配层：IoT 温度传感器模拟
模拟感温龙头 IoT 传感器时序数据（热水/冷水系统）
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Optional, Tuple


class TemperatureSimulator:
    """温度传感器数据模拟器"""

    def __init__(
        self,
        hot_water_base: float = 45.0,
        cold_water_base: float = 20.0,
        noise_std: float = 1.5,
        sample_interval_minutes: int = 15,
    ):
        """
        初始化模拟器

        Args:
            hot_water_base: 热水系统基准温度（°C）
            cold_water_base: 冷水系统基准温度（°C）
            noise_std: 噪声标准差
            sample_interval_minutes: 采样间隔（分钟）
        """
        self.hot_water_base = hot_water_base
        self.cold_water_base = cold_water_base
        self.noise_std = noise_std
        self.sample_interval = sample_interval_minutes

    def _generate_time_range(
        self, days: int, start_date: Optional[datetime] = None
    ) -> pd.DatetimeIndex:
        """生成时间范围"""
        if start_date is None:
            start_date = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)

        periods = days * 24 * (60 // self.sample_interval)
        return pd.date_range(start=start_date, periods=periods, freq=f"{self.sample_interval}T")

    def _sinusoidal_component(
        self, n: int, amplitude: float, period_hours: float, phase: float = 0
    ) -> np.ndarray:
        """生成正弦波分量（模拟每日温度波动）"""
        t = np.arange(n) / (period_hours * 60 / self.sample_interval)
        return amplitude * np.sin(2 * np.pi * t + phase)

    def generate_hot_water_readings(
        self,
        days: int = 7,
        sensor_id: str = "HW_001",
        start_date: Optional[datetime] = None,
    ) -> pd.DataFrame:
        """
        生成热水系统温度读数

        Args:
            days: 天数
            sensor_id: 传感器 ID
            start_date: 开始日期

        Returns:
            DataFrame with columns: timestamp, sensor_id, temperature
        """
        timestamps = self._generate_time_range(days, start_date)
        n = len(timestamps)

        # 正弦波模拟每日波动（振幅约 5°C，日间稍高）
        daily_cycle = self._sinusoidal_component(n, amplitude=5.0, period_hours=24, phase=0)

        # 随机噪声
        noise = np.random.normal(0, self.noise_std, n)

        # 组合：基准 + 每日波动 + 噪声
        temperature = self.hot_water_base + daily_cycle + noise

        # 确保温度在合理范围（35-55°C）
        temperature = np.clip(temperature, 35, 55)

        return pd.DataFrame(
            {
                "timestamp": timestamps,
                "sensor_id": sensor_id,
                "temperature": temperature.round(2),
            }
        )

    def generate_cold_water_readings(
        self,
        days: int = 7,
        sensor_id: str = "CW_001",
        start_date: Optional[datetime] = None,
    ) -> pd.DataFrame:
        """
        生成冷水系统温度读数

        Args:
            days: 天数
            sensor_id: 传感器 ID
            start_date: 开始日期

        Returns:
            DataFrame with columns: timestamp, sensor_id, temperature
        """
        timestamps = self._generate_time_range(days, start_date)
        n = len(timestamps)

        # 正弦波模拟每日波动（振幅约 3°C）
        daily_cycle = self._sinusoidal_component(n, amplitude=3.0, period_hours=24, phase=np.pi)

        # 随机噪声
        noise = np.random.normal(0, self.noise_std, n)

        # 组合：基准 + 每日波动 + 噪声
        temperature = self.cold_water_base + daily_cycle + noise

        # 确保温度在合理范围（15-25°C）
        temperature = np.clip(temperature, 15, 25)

        return pd.DataFrame(
            {
                "timestamp": timestamps,
                "sensor_id": sensor_id,
                "temperature": temperature.round(2),
            }
        )

    def inject_drift(
        self, df: pd.DataFrame, drift_start_day: int, drift_temp_range: Tuple[float, float]
    ) -> pd.DataFrame:
        """
        注入温度漂移（模拟军团菌繁殖危险区间）

        Args:
            df: 输入 DataFrame
            drift_start_day: 漂移开始的天数（0-indexed）
            drift_temp_range: 漂移温度范围 (min, max)

        Returns:
            注入了漂移的 DataFrame
        """
        result = df.copy()
        timestamps = result["timestamp"]
        start_time = timestamps.iloc[0] + timedelta(days=drift_start_day)

        # 找到漂移开始点的索引
        mask = result["timestamp"] >= start_time

        if mask.any():
            # 计算漂移量：将温度推向危险区间
            current_avg = result.loc[mask, "temperature"].mean()
            drift_min, drift_max = drift_temp_range
            target_avg = (drift_min + drift_max) / 2

            # 渐进式漂移（每天增加一些）
            for idx in result[mask].index:
                day_from_start = (result.loc[idx, "timestamp"] - start_time).total_seconds() / 86400
                # 最多偏移到目标均值的 80%
                drift_factor = min(0.8, day_from_start * 0.2)
                drift_amount = (target_avg - current_avg) * drift_factor

                result.loc[idx, "temperature"] = result.loc[idx, "temperature"] + drift_amount

            # 确保温度在目标范围内
            result["temperature"] = result["temperature"].clip(drift_min, drift_max).round(2)

        return result

    def inject_sensor_fault(
        self, df: pd.DataFrame, fault_day: int, fault_temp: float
    ) -> pd.DataFrame:
        """
        注入传感器故障（温度骤降/骤升）

        Args:
            df: 输入 DataFrame
            fault_day: 故障发生的天数（0-indexed）
            fault_temp: 故障时的温度

        Returns:
            注入了故障的 DataFrame
        """
        result = df.copy()
        timestamps = result["timestamp"]
        start_time = timestamps.iloc[0] + timedelta(days=fault_day)

        mask = result["timestamp"] >= start_time

        if mask.any():
            # 故障持续 6 小时
            fault_end = start_time + timedelta(hours=6)
            fault_mask = mask & (result["timestamp"] < fault_end)
            result.loc[fault_mask, "temperature"] = fault_temp

        return result

    def inject_missing_data(self, df: pd.DataFrame, missing_ratio: float = 0.1) -> pd.DataFrame:
        """
        注入数据缺失

        Args:
            df: 输入 DataFrame
            missing_ratio: 缺失比例（0-1）

        Returns:
            注入了缺失数据的 DataFrame
        """
        result = df.copy()
        n = len(result)
        missing_indices = np.random.choice(n, int(n * missing_ratio), replace=False)
        result.loc[missing_indices, "temperature"] = np.nan
        return result

    def generate_readings(
        self,
        days: int = 7,
        sensors: Optional[list] = None,
        include_drift: bool = False,
        drift_day: int = 3,
        include_fault: bool = False,
        fault_day: int = 4,
        fault_temp: float = 5.0,
        include_missing: bool = False,
        missing_ratio: float = 0.1,
    ) -> pd.DataFrame:
        """
        生成多传感器综合读数

        Args:
            days: 天数
            sensors: 传感器配置列表，每项为 (sensor_id, water_type)
            include_drift: 是否注入漂移
            drift_day: 漂移开始的天数
            include_fault: 是否注入传感器故障
            fault_day: 故障发生的天数
            fault_temp: 故障温度
            include_missing: 是否注入数据缺失
            missing_ratio: 缺失比例

        Returns:
            DataFrame with columns: timestamp, sensor_id, temperature, water_type
        """
        if sensors is None:
            sensors = [
                ("HW_001", "hot"),
                ("CW_001", "cold"),
            ]

        dfs = []
        for sensor_id, water_type in sensors:
            if water_type == "hot":
                df = self.generate_hot_water_readings(days, sensor_id)
            else:
                df = self.generate_cold_water_readings(days, sensor_id)

            df["water_type"] = water_type

            # 注入漂移（仅冷水系统）
            if include_drift and water_type == "cold":
                df = self.inject_drift(df, drift_day, (28, 35))

            # 注入故障
            if include_fault:
                df = self.inject_sensor_fault(df, fault_day, fault_temp)

            # 注入缺失
            if include_missing:
                df = self.inject_missing_data(df, missing_ratio)

            dfs.append(df)

        combined = pd.concat(dfs, ignore_index=True)
        combined = combined.sort_values(["timestamp", "sensor_id"]).reset_index(drop=True)

        return combined

    def save_to_csv(self, df: pd.DataFrame, filepath: str) -> None:
        """保存到 CSV 文件"""
        df.to_csv(filepath, index=False)
        print(f"数据已保存到 {filepath}")


def main():
    """命令行入口：生成示例数据"""
    import argparse

    parser = argparse.ArgumentParser(description="生成温度传感器模拟数据")
    parser.add_argument("--days", type=int, default=7, help="天数")
    parser.add_argument("--output", type=str, default="data/sample_readings.csv", help="输出文件路径")
    parser.add_argument("--drift", action="store_true", help="注入温度漂移")
    parser.add_argument("--fault", action="store_true", help="注入传感器故障")
    parser.add_argument("--missing", action="store_true", help="注入数据缺失")

    args = parser.parse_args()

    sim = TemperatureSimulator()

    df = sim.generate_readings(
        days=args.days,
        sensors=[
            ("HW_001", "hot"),
            ("HW_002", "hot"),
            ("CW_001", "cold"),
            ("CW_002", "cold"),
        ],
        include_drift=args.drift,
        include_fault=args.fault,
        include_missing=args.missing,
    )

    sim.save_to_csv(df, args.output)

    print(f"\n数据统计：")
    print(f"  总记录数: {len(df)}")
    print(f"  传感器数: {df['sensor_id'].nunique()}")
    print(f"  温度范围: {df['temperature'].min():.1f}°C - {df['temperature'].max():.1f}°C")


if __name__ == "__main__":
    main()