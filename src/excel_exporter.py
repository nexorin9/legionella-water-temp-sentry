"""
Excel 导出功能
将告警汇总、传感器健康状态、基线历史导出为 Excel 文件（供院感科上报）
"""

import pandas as pd
from datetime import datetime
from typing import List, Dict, Optional
from pathlib import Path

from alert_engine import Alert
from alert_aggregator import AlertEvent, AlertAggregator


class ExcelExporter:
    """Excel 导出器"""

    def __init__(self, output_path: str = 'data/report.xlsx'):
        """
        初始化 Excel 导出器

        Args:
            output_path: 输出文件路径
        """
        self.output_path = output_path

    def export_daily_report(
        self,
        alerts: List[Alert],
        alert_events: List[AlertEvent],
        sensor_health: Optional[Dict] = None,
        baseline_data: Optional[Dict] = None,
    ):
        """
        导出每日报告

        Args:
            alerts: 告警列表
            alert_events: 告警事件列表
            sensor_health: 传感器健康状态（可选）
            baseline_data: 基线数据（可选）
        """
        with pd.ExcelWriter(self.output_path, engine='openpyxl') as writer:
            # Sheet 1: 告警汇总
            self._write_alert_summary(alerts, writer)

            # Sheet 2: 告警事件
            self._write_alert_events(alert_events, writer)

            # Sheet 3: 传感器健康
            if sensor_health:
                self._write_sensor_health(sensor_health, writer)

            # Sheet 4: 基线历史
            if baseline_data:
                self._write_baseline_history(baseline_data, writer)

            # Sheet 5: 原始数据摘要
            self._write_raw_data_summary(alerts, writer)

        print(f"Excel 报告已导出: {self.output_path}")

    def _write_alert_summary(self, alerts: List[Alert], writer: pd.ExcelWriter):
        """写入告警汇总 Sheet"""
        if not alerts:
            df = pd.DataFrame(columns=['时间', '传感器', '级别', '温度', '消息'])
        else:
            data = [
                {
                    '时间': a.timestamp.strftime('%Y-%m-%d %H:%M'),
                    '传感器': a.sensor_id,
                    '级别': a.level,
                    '温度': f"{a.temperature:.1f}°C",
                    '消息': a.message,
                }
                for a in alerts
            ]
            df = pd.DataFrame(data)

        df.to_excel(writer, sheet_name='告警汇总', index=False)

        # 格式化
        worksheet = writer.sheets['告警汇总']
        worksheet.column_dimensions['A'].width = 20
        worksheet.column_dimensions['B'].width = 10
        worksheet.column_dimensions['C'].width = 10
        worksheet.column_dimensions['D'].width = 10
        worksheet.column_dimensions['E'].width = 50

    def _write_alert_events(self, events: List[AlertEvent], writer: pd.ExcelWriter):
        """写入告警事件 Sheet"""
        if not events:
            df = pd.DataFrame(columns=['传感器', '开始时间', '结束时间', '持续分钟', '级别', '告警数', '最高温', '最低温', '平均温'])
        else:
            data = [
                {
                    '传感器': e.sensor_id,
                    '开始时间': e.start_time.strftime('%Y-%m-%d %H:%M'),
                    '结束时间': e.end_time.strftime('%Y-%m-%d %H:%M'),
                    '持续分钟': e.duration_minutes,
                    '级别': e.severity,
                    '告警数': e.alert_count,
                    '最高温': f"{e.max_temperature:.1f}°C",
                    '最低温': f"{e.min_temperature:.1f}°C",
                    '平均温': f"{e.avg_temperature:.1f}°C",
                }
                for e in events
            ]
            df = pd.DataFrame(data)

        df.to_excel(writer, sheet_name='告警事件', index=False)

        worksheet = writer.sheets['告警事件']
        for col in ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'I']:
            worksheet.column_dimensions[col].width = 15

    def _write_sensor_health(self, health_data: Dict, writer: pd.ExcelWriter):
        """写入传感器健康 Sheet"""
        if not health_data:
            df = pd.DataFrame(columns=['传感器', '状态', '最后数据时间', '备注'])
        else:
            data = [
                {
                    '传感器': sensor_id,
                    '状态': info.get('status', 'unknown'),
                    '最后数据时间': info.get('last_data_time', 'N/A'),
                    '备注': info.get('note', ''),
                }
                for sensor_id, info in health_data.items()
            ]
            df = pd.DataFrame(data)

        df.to_excel(writer, sheet_name='传感器健康', index=False)

        worksheet = writer.sheets['传感器健康']
        for col in ['A', 'B', 'C', 'D']:
            worksheet.column_dimensions[col].width = 20

    def _write_baseline_history(self, baseline_data: Dict, writer: pd.ExcelWriter):
        """写入基线历史 Sheet"""
        if not baseline_data:
            df = pd.DataFrame(columns=['传感器', '目标温度', '均值', '标准差', 'UCL', 'LCL', '更新時間'])
        else:
            data = [
                {
                    '传感器': sensor_id,
                    '目标温度': f"{record.target:.1f}°C",
                    '均值': f"{record.mean:.2f}°C",
                    '标准差': f"{record.std:.2f}",
                    'UCL': f"{record.ucl:.2f}°C",
                    'LCL': f"{record.lcl:.2f}°C",
                    '更新時間': record.updated_at,
                }
                for sensor_id, record in baseline_data.items()
            ]
            df = pd.DataFrame(data)

        df.to_excel(writer, sheet_name='基线历史', index=False)

        worksheet = writer.sheets['基线历史']
        for col in ['A', 'B', 'C', 'D', 'E', 'F', 'G']:
            worksheet.column_dimensions[col].width = 15

    def _write_raw_data_summary(self, alerts: List[Alert], writer: pd.ExcelWriter):
        """写入原始数据摘要 Sheet"""
        # 按传感器和级别统计
        if not alerts:
            summary_df = pd.DataFrame(columns=['传感器', '级别', '数量'])
        else:
            stats = {}
            for a in alerts:
                key = (a.sensor_id, a.level)
                stats[key] = stats.get(key, 0) + 1

            data = [
                {'传感器': sensor_id, '级别': level, '数量': count}
                for (sensor_id, level), count in stats.items()
            ]
            summary_df = pd.DataFrame(data)

        summary_df.to_excel(writer, sheet_name='原始数据摘要', index=False)

        worksheet = writer.sheets['原始数据摘要']
        for col in ['A', 'B', 'C']:
            worksheet.column_dimensions[col].width = 15


def main():
    """命令行测试"""
    import argparse

    parser = argparse.ArgumentParser(description="Excel 导出测试")
    parser.add_argument('--input', '-i', required=True, help='输入 CSV 文件')
    parser.add_argument('--output', '-o', default='data/report.xlsx', help='输出 Excel 文件')
    parser.add_argument('--window', type=int, default=30, help='告警合并窗口（分钟）')

    args = parser.parse_args()

    # 加载数据
    print(f"加载数据: {args.input}")
    df = pd.read_csv(args.input, parse_dates=['timestamp'])

    # 生成告警
    from alert_engine import AlertEngine
    engine = AlertEngine()
    alerts = engine.generate_alerts(df)

    # 聚合
    aggregator = AlertAggregator(merge_window_minutes=args.window)
    events = aggregator.aggregate_alerts(alerts)

    # 导出
    exporter = ExcelExporter(args.output)
    exporter.export_daily_report(alerts, events)


if __name__ == "__main__":
    main()