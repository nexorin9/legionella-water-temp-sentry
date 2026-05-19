"""
告警规则引擎
基于温度阈值和 EWMA 控制图结果，生成多级告警
"""

from dataclasses import dataclass
from typing import List, Optional, Tuple
import pandas as pd
from datetime import datetime


@dataclass
class Alert:
    """告警对象"""
    level: str  # 'info', 'warning', 'critical'
    message: str
    sensor_id: str
    timestamp: datetime
    temperature: float
    ewma_value: Optional[float] = None


class AlertRule:
    """告警规则"""

    # 温度阈值（°C）
    LOW_TEMP_THRESHOLD = 20.0  # 低温告警阈值
    HIGH_TEMP_THRESHOLD = 45.0  # 高温告警阈值
    DANGER_ZONE_MIN = 20.0  # 军团菌繁殖危险区间下限
    DANGER_ZONE_MAX = 45.0  # 军团菌繁殖危险区间上限

    def __init__(self, danger_zone_min: float = 20.0, danger_zone_max: float = 45.0):
        """
        初始化告警规则

        Args:
            danger_zone_min: 危险区间温度下限
            danger_zone_max: 危险区间温度上限
        """
        self.danger_zone_min = danger_zone_min
        self.danger_zone_max = danger_zone_max

    def evaluate_temperature(self, temperature: float) -> str:
        """
        评估温度级别

        Args:
            temperature: 温度值

        Returns:
            告警级别: 'info', 'warning', 'critical'
        """
        if temperature < self.danger_zone_min:
            return 'info'  # 低温告警
        elif temperature > self.danger_zone_max:
            return 'critical'  # 高温告警
        else:
            return 'warning'  # 军团菌繁殖区间

    def get_message(self, level: str, temperature: float) -> str:
        """
        获取告警消息

        Args:
            level: 告警级别
            temperature: 温度值

        Returns:
            告警消息
        """
        if level == 'info':
            return f"低温告警：温度 {temperature:.1f}°C 低于 {self.danger_zone_min}°C，注意防冻"
        elif level == 'warning':
            return f"军团菌繁殖区间：温度 {temperature:.1f}°C 处于 {self.danger_zone_min}-{self.danger_zone_max}°C 危险区间"
        else:  # critical
            return f"高温告警：温度 {temperature:.1f}°C 超过 {self.danger_zone_max}°C，烫伤风险"


class AlertEngine:
    """告警引擎"""

    def __init__(self, rule: Optional[AlertRule] = None):
        """
        初始化告警引擎

        Args:
            rule: 告警规则，如果为 None 则使用默认规则
        """
        self.rule = rule if rule is not None else AlertRule()

    def generate_alerts(
        self,
        df: pd.DataFrame,
        ewma_results: Optional[dict] = None,
    ) -> List[Alert]:
        """
        从温度数据生成告警

        Args:
            df: DataFrame with columns: timestamp, sensor_id, temperature
            ewma_results: 可选的 EWMA 结果 dict(sensor_id -> EWMAResult)

        Returns:
            告警列表
        """
        alerts = []

        for _, row in df.iterrows():
            level = self.rule.evaluate_temperature(row['temperature'])
            message = self.rule.get_message(level, row['temperature'])

            # 如果有 EWMA 结果，获取对应的 ewma 值
            ewma_value = None
            if ewma_results and row['sensor_id'] in ewma_results:
                sensor_id = row['sensor_id']
                # 找到对应时间的 ewma 值（简化处理：取最近的）
                ewma_value = None  # 简化，实际应该根据时间索引

            alert = Alert(
                level=level,
                message=message,
                sensor_id=row['sensor_id'],
                timestamp=row['timestamp'],
                temperature=row['temperature'],
                ewma_value=ewma_value,
            )
            alerts.append(alert)

        return alerts

    def filter_alerts(
        self,
        alerts: List[Alert],
        level: Optional[str] = None,
        sensor_ids: Optional[List[str]] = None,
    ) -> List[Alert]:
        """
        过滤告警

        Args:
            alerts: 告警列表
            level: 告警级别过滤（info/warning/critical）
            sensor_ids: 传感器 ID 列表

        Returns:
            过滤后的告警列表
        """
        result = alerts

        if level:
            result = [a for a in result if a.level == level]

        if sensor_ids:
            result = [a for a in result if a.sensor_id in sensor_ids]

        return result

    def get_alert_summary(self, alerts: List[Alert]) -> dict:
        """
        获取告警汇总

        Args:
            alerts: 告警列表

        Returns:
            汇总字典
        """
        summary = {
            'total': len(alerts),
            'info': 0,
            'warning': 0,
            'critical': 0,
            'sensors': set(),
        }

        for alert in alerts:
            summary[alert.level] += 1
            summary['sensors'].add(alert.sensor_id)

        summary['sensors'] = list(summary['sensors'])
        return summary

    def alerts_to_dataframe(self, alerts: List[Alert]) -> pd.DataFrame:
        """
        将告警列表转换为 DataFrame

        Args:
            alerts: 告警列表

        Returns:
            DataFrame
        """
        if not alerts:
            return pd.DataFrame(columns=['timestamp', 'sensor_id', 'level', 'temperature', 'message'])

        data = [
            {
                'timestamp': a.timestamp,
                'sensor_id': a.sensor_id,
                'level': a.level,
                'temperature': a.temperature,
                'message': a.message,
            }
            for a in alerts
        ]
        return pd.DataFrame(data)


def main():
    """命令行测试"""
    import argparse

    parser = argparse.ArgumentParser(description="告警引擎测试")
    parser.add_argument("--input", type=str, required=True, help="输入 CSV 文件")
    parser.add_argument("--severity", type=str, choices=['info', 'warning', 'critical'], help="过滤告警级别")

    args = parser.parse_args()

    # 读取数据
    df = pd.read_csv(args.input, parse_dates=['timestamp'])

    # 生成告警
    engine = AlertEngine()
    alerts = engine.generate_alerts(df)

    print(f"共生成 {len(alerts)} 条告警")

    # 过滤
    if args.severity:
        alerts = engine.filter_alerts(alerts, level=args.severity)
        print(f"过滤后 {len(alerts)} 条 {args.severity} 告警")

    # 汇总
    summary = engine.get_alert_summary(alerts)
    print(f"\n告警汇总:")
    print(f"  总数: {summary['total']}")
    print(f"  Info: {summary['info']}")
    print(f"  Warning: {summary['warning']}")
    print(f"  Critical: {summary['critical']}")
    print(f"  涉及传感器: {summary['sensors']}")

    # 显示前 10 条
    print(f"\n前 10 条告警:")
    for alert in alerts[:10]:
        print(f"  [{alert.level.upper()}] {alert.sensor_id}: {alert.message}")


if __name__ == "__main__":
    main()