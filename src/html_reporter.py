"""
HTML 可视化看板
生成温度时序图 + EWMA 控制图 + 告警时间线的静态 HTML 报告
"""

import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')  # 无 GUI 后端
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from datetime import datetime
from typing import Optional, List, Dict
from pathlib import Path
import base64
from io import BytesIO

from ewma_engine import EWMAChart
from alert_engine import AlertEngine


class TemperatureChart:
    """温度时序图"""

    def __init__(self, df: pd.DataFrame, alerts: List = None):
        """
        初始化

        Args:
            df: DataFrame with columns: timestamp, sensor_id, temperature
            alerts: 可选的告警列表
        """
        self.df = df
        self.alerts = alerts or []

    def plot(self, sensor_ids: Optional[List[str]] = None) -> BytesIO:
        """
        绘制温度时序图

        Args:
            sensor_ids: 可选，要绘制的传感器 ID 列表

        Returns:
            PNG 图片的 BytesIO 对象
        """
        if sensor_ids:
            plot_df = self.df[self.df['sensor_id'].isin(sensor_ids)]
        else:
            plot_df = self.df

        fig, ax = plt.subplots(figsize=(14, 6))

        for sensor_id in plot_df['sensor_id'].unique():
            sensor_data = plot_df[plot_df['sensor_id'] == sensor_id]
            ax.plot(
                sensor_data['timestamp'],
                sensor_data['temperature'],
                label=sensor_id,
                alpha=0.8,
            )

        # 绘制控制线
        ax.axhline(y=20, color='blue', linestyle='--', alpha=0.5, label='低温阈值 (20°C)')
        ax.axhline(y=45, color='red', linestyle='--', alpha=0.5, label='高温阈值 (45°C)')
        ax.axhline(y=35, color='orange', linestyle='--', alpha=0.3, label='危险区间上限')

        ax.set_xlabel('时间')
        ax.set_ylabel('温度 (°C)')
        ax.set_title('感温龙头温度时序图')
        ax.legend(loc='upper right')
        ax.grid(True, alpha=0.3)

        # 设置日期格式
        ax.xaxis.set_major_formatter(mdates.DateFormatter('%m-%d %H:%M'))
        plt.xticks(rotation=45)

        plt.tight_layout()

        buf = BytesIO()
        plt.savefig(buf, format='png', dpi=100)
        buf.seek(0)
        plt.close()

        return buf


class EWMAPlotChart:
    """EWMA 控制图"""

    def __init__(self, df: pd.DataFrame, ewma_results: Dict):
        """
        初始化

        Args:
            df: DataFrame with columns: timestamp, sensor_id, temperature
            ewma_results: dict(sensor_id -> EWMAResult)
        """
        self.df = df
        self.ewma_results = ewma_results

    def plot(self, sensor_id: str) -> BytesIO:
        """
        绘制单个传感器的 EWMA 控制图

        Args:
            sensor_id: 传感器 ID

        Returns:
            PNG 图片的 BytesIO 对象
        """
        sensor_data = self.df[self.df['sensor_id'] == sensor_id]['temperature'].values
        timestamps = self.df[self.df['sensor_id'] == sensor_id]['timestamp']

        result = self.ewma_results.get(sensor_id)
        if result is None:
            return None

        fig, ax = plt.subplots(figsize=(14, 6))

        # 绘制温度数据
        ax.plot(timestamps, sensor_data, 'b-', alpha=0.5, label='温度')

        # 绘制 EWMA 曲线
        ax.plot(timestamps, result.ewma, 'r-', linewidth=2, label='EWMA')

        # 绘制控制限
        ax.axhline(y=result.ucl, color='red', linestyle='--', label=f'UCL ({result.ucl:.1f}°C)')
        ax.axhline(y=result.lcl, color='red', linestyle='--', label=f'LCL ({result.lcl:.1f}°C)')
        ax.axhline(y=result.target, color='green', linestyle='-', label=f'Target ({result.target:.1f}°C)')

        # 标注异常点
        if result.anomaly_indices:
            anomaly_times = [timestamps.iloc[i] for i in result.anomaly_indices if i < len(timestamps)]
            anomaly_temps = [sensor_data[i] for i in result.anomaly_indices if i < len(sensor_data)]
            ax.scatter(anomaly_times, anomaly_temps, color='red', s=50, zorder=5, label=f'异常点 ({len(result.anomaly_indices)})')

        ax.set_xlabel('时间')
        ax.set_ylabel('温度 (°C)')
        ax.set_title(f'传感器 {sensor_id} - EWMA 控制图')
        ax.legend(loc='upper right')
        ax.grid(True, alpha=0.3)

        ax.xaxis.set_major_formatter(mdates.DateFormatter('%m-%d %H:%M'))
        plt.xticks(rotation=45)

        plt.tight_layout()

        buf = BytesIO()
        plt.savefig(buf, format='png', dpi=100)
        buf.seek(0)
        plt.close()

        return buf


class AlertTimelineChart:
    """告警时间线"""

    def __init__(self, alerts: List):
        """
        初始化

        Args:
            alerts: 告警列表
        """
        self.alerts = alerts

    def plot(self) -> BytesIO:
        """
        绘制告警时间线

        Returns:
            PNG 图片的 BytesIO 对象
        """
        if not self.alerts:
            # 无告警时返回空图
            fig, ax = plt.subplots(figsize=(14, 4))
            ax.text(0.5, 0.5, '无告警', ha='center', va='center', fontsize=16)
            ax.set_xlim(0, 1)
            ax.set_ylim(0, 1)
            ax.axis('off')

            buf = BytesIO()
            plt.savefig(buf, format='png', dpi=100)
            buf.seek(0)
            plt.close()
            return buf

        # 按传感器分组
        sensor_alerts = {}
        for alert in self.alerts:
            if alert.sensor_id not in sensor_alerts:
                sensor_alerts[alert.sensor_id] = []
            sensor_alerts[alert.sensor_id].append(alert)

        n_sensors = len(sensor_alerts)
        fig, ax = plt.subplots(figsize=(14, max(4, n_sensors * 1.5)))

        colors = {'info': 'blue', 'warning': 'orange', 'critical': 'red'}

        for idx, (sensor_id, alerts) in enumerate(sensor_alerts.items()):
            for alert in alerts:
                color = colors.get(alert.level, 'gray')
                ax.scatter(
                    alert.timestamp,
                    idx,
                    color=color,
                    s=100,
                    alpha=0.7,
                    marker='o' if alert.level == 'critical' else 's',
                )

            # 绘制传感器行的背景
            ax.axhline(y=idx, color='gray', linestyle='-', alpha=0.2)

        ax.set_yticks(range(n_sensors))
        ax.set_yticklabels(list(sensor_alerts.keys()))
        ax.set_xlabel('时间')
        ax.set_title('告警时间线')
        ax.grid(True, alpha=0.3)

        ax.xaxis.set_major_formatter(mdates.DateFormatter('%m-%d %H:%M'))
        plt.xticks(rotation=45)

        # 添加图例
        legend_elements = [
            plt.scatter([], [], color='blue', s=100, marker='s', label='Info'),
            plt.scatter([], [], color='orange', s=100, marker='s', label='Warning'),
            plt.scatter([], [], color='red', s=100, marker='o', label='Critical'),
        ]
        ax.legend(handles=legend_elements, loc='upper right')

        plt.tight_layout()

        buf = BytesIO()
        plt.savefig(buf, format='png', dpi=100)
        buf.seek(0)
        plt.close()

        return buf


class HTMLReporter:
    """HTML 报告生成器"""

    def __init__(self, df: pd.DataFrame, alerts: List, ewma_results: Dict):
        """
        初始化

        Args:
            df: DataFrame with columns: timestamp, sensor_id, temperature
            alerts: 告警列表
            ewma_results: dict(sensor_id -> EWMAResult)
        """
        self.df = df
        self.alerts = alerts
        self.ewma_results = ewma_results

    def _image_to_base64(self, buf: BytesIO) -> str:
        """将 BytesIO 图片转换为 base64 字符串"""
        return base64.b64encode(buf.getvalue()).decode('utf-8')

    def _generate_temp_chart(self) -> str:
        """生成温度时序图"""
        chart = TemperatureChart(self.df, self.alerts)
        buf = chart.plot()
        return self._image_to_base64(buf)

    def _generate_ewma_charts(self) -> Dict[str, str]:
        """生成各传感器的 EWMA 控制图"""
        charts = {}
        for sensor_id in self.df['sensor_id'].unique():
            chart = EWMAPlotChart(self.df, self.ewma_results)
            buf = chart.plot(sensor_id)
            if buf:
                charts[sensor_id] = self._image_to_base64(buf)
        return charts

    def _generate_alert_timeline(self) -> str:
        """生成告警时间线"""
        chart = AlertTimelineChart(self.alerts)
        buf = chart.plot()
        return self._image_to_base64(buf)

    def generate_html_report(self, output_path: str = 'report.html'):
        """
        生成 HTML 报告

        Args:
            output_path: 输出文件路径
        """
        # 生成各图表
        temp_chart_b64 = self._generate_temp_chart()
        ewma_charts = self._generate_ewma_charts()
        alert_timeline_b64 = self._generate_alert_timeline()

        # 生成告警汇总
        engine = AlertEngine()
        summary = engine.get_alert_summary(self.alerts)

        # 传感器列表
        sensors = self.df['sensor_id'].unique().tolist()

        # 构建 HTML
        html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>军团菌水温预警报告</title>
    <style>
        body {{
            font-family: 'Microsoft YaHei', Arial, sans-serif;
            margin: 20px;
            background-color: #f5f5f5;
        }}
        .container {{
            max-width: 1400px;
            margin: 0 auto;
        }}
        h1 {{
            color: #2c3e50;
            text-align: center;
            padding: 20px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            border-radius: 10px;
        }}
        .summary {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 20px;
            margin: 20px 0;
        }}
        .card {{
            background: white;
            padding: 20px;
            border-radius: 10px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
            text-align: center;
        }}
        .card h3 {{
            margin: 0;
            color: #666;
            font-size: 14px;
        }}
        .card .value {{
            font-size: 32px;
            font-weight: bold;
            color: #2c3e50;
            margin: 10px 0;
        }}
        .card.warning {{ background: #fff3cd; }}
        .card.critical {{ background: #f8d7da; }}
        .chart-section {{
            background: white;
            padding: 20px;
            border-radius: 10px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
            margin: 20px 0;
        }}
        .chart-section h2 {{
            color: #2c3e50;
            border-bottom: 2px solid #667eea;
            padding-bottom: 10px;
        }}
        .chart-container {{
            text-align: center;
            margin: 20px 0;
        }}
        .chart-container img {{
            max-width: 100%;
            height: auto;
            border: 1px solid #ddd;
            border-radius: 5px;
        }}
        .ewma-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(600px, 1fr));
            gap: 20px;
        }}
        .sensor-list {{
            background: white;
            padding: 20px;
            border-radius: 10px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
            margin: 20px 0;
        }}
        .sensor-tag {{
            display: inline-block;
            background: #667eea;
            color: white;
            padding: 5px 15px;
            border-radius: 20px;
            margin: 5px;
        }}
        .footer {{
            text-align: center;
            margin-top: 40px;
            color: #666;
            font-size: 12px;
        }}
    </style>
</head>
<body>
    <div class="container">
        <h1>军团菌水温先行预警系统 - 分析报告</h1>

        <div class="summary">
            <div class="card">
                <h3>记录总数</h3>
                <div class="value">{len(self.df)}</div>
            </div>
            <div class="card">
                <h3>传感器数量</h3>
                <div class="value">{len(sensors)}</div>
            </div>
            <div class="card warning">
                <h3>Warning 告警</h3>
                <div class="value">{summary['warning']}</div>
            </div>
            <div class="card critical">
                <h3>Critical 告警</h3>
                <div class="value">{summary['critical']}</div>
            </div>
        </div>

        <div class="sensor-list">
            <h3>监测传感器</h3>
            {''.join(f'<span class="sensor-tag">{s}</span>' for s in sensors)}
        </div>

        <div class="chart-section">
            <h2>温度时序图</h2>
            <div class="chart-container">
                <img src="data:image/png;base64,{temp_chart_b64}" alt="温度时序图">
            </div>
        </div>

        <div class="chart-section">
            <h2>EWMA 控制图</h2>
            <div class="ewma-grid">
                {''.join(f'''
                <div class="chart-container">
                    <h4>{sensor_id}</h4>
                    <img src="data:image/png;base64,{b64}" alt="{sensor_id} EWMA">
                </div>''' for sensor_id, b64 in ewma_charts.items())}
            </div>
        </div>

        <div class="chart-section">
            <h2>告警时间线</h2>
            <div class="chart-container">
                <img src="data:image/png;base64,{alert_timeline_b64}" alt="告警时间线">
            </div>
        </div>

        <div class="footer">
            <p>生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
            <p>军团菌水温先行预警系统</p>
        </div>
    </div>
</body>
</html>"""

        # 写入文件
        Path(output_path).write_text(html, encoding='utf-8')
        print(f"HTML 报告已生成: {output_path}")


def main():
    """命令行入口"""
    import argparse

    parser = argparse.ArgumentParser(description="生成 HTML 报告")
    parser.add_argument('--input', '-i', required=True, help='输入 CSV 文件')
    parser.add_argument('--output', '-o', default='report.html', help='输出 HTML 文件')
    parser.add_argument('--lambda', type=float, default=0.2, dest='lambda_param', help='EWMA 平滑系数')
    parser.add_argument('--l-limit', type=float, default=2.5, dest='l_limit', help='控制限系数')

    args = parser.parse_args()

    # 加载数据
    print(f"加载数据: {args.input}")
    df = pd.read_csv(args.input, parse_dates=['timestamp'])

    # 计算 EWMA
    ewma_results = {}
    for sensor_id in df['sensor_id'].unique():
        sensor_data = df[df['sensor_id'] == sensor_id]['temperature'].values
        target = 50.0 if 'HW' in sensor_id else 20.0
        chart = EWMAChart(lambda_param=args.lambda_param, l_param=args.l_limit, target=target)
        ewma_results[sensor_id] = chart.detect_anomalies(sensor_data)

    # 生成告警
    engine = AlertEngine()
    alerts = engine.generate_alerts(df, ewma_results)

    # 生成报告
    reporter = HTMLReporter(df, alerts, ewma_results)
    reporter.generate_html_report(args.output)


if __name__ == "__main__":
    main()