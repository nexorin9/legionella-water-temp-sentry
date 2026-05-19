"""
告警去重和聚合功能
对同一传感器的连续告警合并为「告警事件」，计算持续时长
"""

from dataclasses import dataclass
from typing import List, Optional, Dict
from datetime import datetime, timedelta
import pandas as pd

from alert_engine import Alert


@dataclass
class AlertEvent:
    """告警事件"""
    sensor_id: str
    start_time: datetime
    end_time: datetime
    duration_minutes: float
    severity: str  # 'info', 'warning', 'critical'
    alert_count: int  # 合并的告警数量
    max_temperature: float
    min_temperature: float
    avg_temperature: float


class AlertAggregator:
    """告警聚合器"""

    def __init__(self, merge_window_minutes: int = 30):
        """
        初始化告警聚合器

        Args:
            merge_window_minutes: 合并窗口（分钟），超过此时间间隔的告警视为不同事件
        """
        self.merge_window = timedelta(minutes=merge_window_minutes)

    def aggregate_alerts(self, alerts: List[Alert]) -> List[AlertEvent]:
        """
        将告警列表聚合为告警事件

        Args:
            alerts: 告警列表（应按时间排序）

        Returns:
            告警事件列表
        """
        if not alerts:
            return []

        # 按传感器分组
        sensor_alerts: Dict[str, List[Alert]] = {}
        for alert in alerts:
            if alert.sensor_id not in sensor_alerts:
                sensor_alerts[alert.sensor_id] = []
            sensor_alerts[alert.sensor_id].append(alert)

        events = []

        for sensor_id, sensor_alert_list in sensor_alerts.items():
            # 按时间排序
            sensor_alert_list.sort(key=lambda a: a.timestamp)

            # 合并连续告警
            current_event = None
            temps = []

            for alert in sensor_alert_list:
                if current_event is None:
                    # 开始新事件
                    current_event = {
                        'sensor_id': alert.sensor_id,
                        'start_time': alert.timestamp,
                        'end_time': alert.timestamp,
                        'severity': alert.level,
                        'alert_count': 1,
                        'temps': [alert.temperature],
                    }
                elif (alert.timestamp - current_event['end_time']) <= self.merge_window and alert.level == current_event['severity']:
                    # 扩展当前事件
                    current_event['end_time'] = alert.timestamp
                    current_event['alert_count'] += 1
                    current_event['temps'].append(alert.temperature)
                else:
                    # 保存当前事件，开始新事件
                    events.append(self._create_event(current_event))
                    current_event = {
                        'sensor_id': alert.sensor_id,
                        'start_time': alert.timestamp,
                        'end_time': alert.timestamp,
                        'severity': alert.level,
                        'alert_count': 1,
                        'temps': [alert.temperature],
                    }

            # 保存最后一个事件
            if current_event is not None:
                events.append(self._create_event(current_event))

        return events

    def _create_event(self, event_data: dict) -> AlertEvent:
        """创建 AlertEvent 对象"""
        duration = (event_data['end_time'] - event_data['start_time']).total_seconds() / 60
        temps = event_data['temps']

        return AlertEvent(
            sensor_id=event_data['sensor_id'],
            start_time=event_data['start_time'],
            end_time=event_data['end_time'],
            duration_minutes=round(duration, 1),
            severity=event_data['severity'],
            alert_count=event_data['alert_count'],
            max_temperature=max(temps),
            min_temperature=min(temps),
            avg_temperature=sum(temps) / len(temps),
        )

    def get_alert_summary(self, events: List[AlertEvent]) -> Dict:
        """
        获取告警事件汇总

        Args:
            events: 告警事件列表

        Returns:
            汇总字典
        """
        if not events:
            return {
                'total_events': 0,
                'total_duration_minutes': 0,
                'by_severity': {'info': 0, 'warning': 0, 'critical': 0},
                'by_sensor': {},
                'longest_event': None,
            }

        by_severity = {'info': 0, 'warning': 0, 'critical': 0}
        by_sensor: Dict[str, int] = {}
        total_duration = 0
        longest_event = None

        for event in events:
            by_severity[event.severity] += 1
            by_sensor[event.sensor_id] = by_sensor.get(event.sensor_id, 0) + 1
            total_duration += event.duration_minutes

            if longest_event is None or event.duration_minutes > longest_event.duration_minutes:
                longest_event = event

        return {
            'total_events': len(events),
            'total_duration_minutes': round(total_duration, 1),
            'by_severity': by_severity,
            'by_sensor': by_sensor,
            'longest_event': {
                'sensor_id': longest_event.sensor_id,
                'duration_minutes': longest_event.duration_minutes,
                'severity': longest_event.severity,
            } if longest_event else None,
        }

    def filter_events(
        self,
        events: List[AlertEvent],
        severity: Optional[str] = None,
        sensor_ids: Optional[List[str]] = None,
        min_duration: Optional[float] = None,
    ) -> List[AlertEvent]:
        """
        过滤告警事件

        Args:
            events: 告警事件列表
            severity: 告警级别过滤
            sensor_ids: 传感器 ID 列表
            min_duration: 最短持续时间（分钟）

        Returns:
            过滤后的事件列表
        """
        result = events

        if severity:
            result = [e for e in result if e.severity == severity]

        if sensor_ids:
            result = [e for e in result if e.sensor_id in sensor_ids]

        if min_duration is not None:
            result = [e for e in result if e.duration_minutes >= min_duration]

        return result

    def events_to_dataframe(self, events: List[AlertEvent]) -> pd.DataFrame:
        """
        将告警事件转换为 DataFrame

        Args:
            events: 告警事件列表

        Returns:
            DataFrame
        """
        if not events:
            return pd.DataFrame(columns=[
                'sensor_id', 'start_time', 'end_time', 'duration_minutes',
                'severity', 'alert_count', 'max_temperature', 'min_temperature', 'avg_temperature'
            ])

        data = [
            {
                'sensor_id': e.sensor_id,
                'start_time': e.start_time,
                'end_time': e.end_time,
                'duration_minutes': e.duration_minutes,
                'severity': e.severity,
                'alert_count': e.alert_count,
                'max_temperature': e.max_temperature,
                'min_temperature': e.min_temperature,
                'avg_temperature': e.avg_temperature,
            }
            for e in events
        ]

        return pd.DataFrame(data)


def main():
    """命令行测试"""
    import argparse
    from datetime import timedelta

    parser = argparse.ArgumentParser(description="告警聚合测试")
    parser.add_argument('--input', '-i', required=True, help='输入 CSV 文件')
    parser.add_argument('--window', type=int, default=30, help='合并窗口（分钟）')
    parser.add_argument('--severity', help='过滤告警级别')

    args = parser.parse_args()

    # 加载数据
    df = pd.read_csv(args.input, parse_dates=['timestamp'])

    # 生成告警
    from alert_engine import AlertEngine
    engine = AlertEngine()
    alerts = engine.generate_alerts(df)

    print(f"共 {len(alerts)} 条告警")

    # 聚合
    aggregator = AlertAggregator(merge_window_minutes=args.window)
    events = aggregator.aggregate_alerts(alerts)

    print(f"聚合为 {len(events)} 个告警事件")

    # 过滤
    if args.severity:
        events = aggregator.filter_events(events, severity=args.severity)
        print(f"过滤后 {len(events)} 个 {args.severity} 事件")

    # 汇总
    summary = aggregator.get_alert_summary(events)
    print(f"\n告警事件汇总:")
    print(f"  总事件数: {summary['total_events']}")
    print(f"  总持续时间: {summary['total_duration_minutes']} 分钟")
    print(f"  按级别: {summary['by_severity']}")
    print(f"  按传感器: {summary['by_sensor']}")
    if summary['longest_event']:
        le = summary['longest_event']
        print(f"  最长事件: {le['sensor_id']} - {le['duration_minutes']} 分钟 ({le['severity']})")

    # 显示前 10 个事件
    print(f"\n前 10 个告警事件:")
    for event in events[:10]:
        print(f"  [{event.severity}] {event.sensor_id}: {event.start_time.strftime('%H:%M')} - {event.end_time.strftime('%H:%M')} ({event.duration_minutes}分钟, {event.alert_count}条)")


if __name__ == "__main__":
    main()