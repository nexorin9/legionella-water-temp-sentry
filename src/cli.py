"""
CLI 主程序入口
命令行温度监控分析工具
"""

import argparse
import sys
import json
import pandas as pd
from datetime import datetime
from pathlib import Path

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich import box

from src.data_simulator import TemperatureSimulator
from src.ewma_engine import EWMAChart
from src.alert_engine import AlertEngine, AlertRule


console = Console()


def load_data(filepath: str) -> pd.DataFrame:
    """加载 CSV 数据"""
    try:
        df = pd.read_csv(filepath, parse_dates=['timestamp'])
        return df
    except Exception as e:
        console.print(f"[red]错误：无法加载数据文件 {filepath}: {e}[/red]")
        sys.exit(1)


def run_analysis(args):
    """执行分析主流程"""
    # 加载数据
    console.print(f"[cyan]加载数据: {args.input}[/cyan]")
    df = load_data(args.input)

    console.print(f"[green]数据加载成功: {len(df)} 条记录, {df['sensor_id'].nunique()} 个传感器[/green]")

    # 获取唯一传感器
    sensors = df['sensor_id'].unique()
    all_alerts = []
    ewma_results = {}

    # 对每个传感器执行 EWMA 分析
    for sensor_id in sensors:
        sensor_data = df[df['sensor_id'] == sensor_id]['temperature'].values

        # 确定目标值（冷水系统用 20°C，热水系统用 50°C）
        if 'HW' in sensor_id:  # 热水
            target = args.target_hot if args.target_hot else 50.0
        else:  # 冷水
            target = args.target_cold if args.target_cold else 20.0

        # 计算 EWMA
        chart = EWMAChart(
            lambda_param=args.lambda_param,
            l_param=args.l_limit,
            target=target,
        )
        result = chart.detect_anomalies(sensor_data)
        ewma_results[sensor_id] = result

        if result.anomaly_indices:
            console.print(f"[yellow]传感器 {sensor_id}: 检测到 {len(result.anomaly_indices)} 个异常点 (UCL={result.ucl:.1f}, LCL={result.lcl:.1f})[/yellow]")

    # 生成告警
    engine = AlertEngine()
    alerts = engine.generate_alerts(df, ewma_results)

    # 过滤告警
    if args.severity_filter and args.severity_filter != 'all':
        alerts = engine.filter_alerts(alerts, level=args.severity_filter)

    if args.sensor_filter:
        alerts = engine.filter_alerts(alerts, sensor_ids=args.sensor_filter.split(','))

    # 输出结果
    if args.output_format == 'json':
        output_json(args, df, alerts, ewma_results)
    else:
        output_text(args, df, alerts, ewma_results)


def output_text(args, df, alerts, ewma_results):
    """文本输出"""
    console.print("\n")
    console.print(Panel.fit("[bold cyan]军团菌水温预警系统 - 分析报告[/bold cyan]"))

    # 汇总信息
    summary_table = Table(box=box.ROUNDED)
    summary_table.add_column("项目", style="cyan")
    summary_table.add_column("值", style="green")

    summary_table.add_row("数据文件", args.input)
    summary_table.add_row("记录数", str(len(df)))
    summary_table.add_row("传感器数", str(df['sensor_id'].nunique()))
    summary_table.add_row("告警总数", str(len(alerts)))

    # 告警级别统计
    engine = AlertEngine()
    summary = engine.get_alert_summary(alerts)
    summary_table.add_row("Info 告警", str(summary['info']))
    summary_table.add_row("Warning 告警", str(summary['warning']))
    summary_table.add_row("Critical 告警", str(summary['critical']))

    console.print(summary_table)
    console.print("\n")

    # 告警详情
    if alerts:
        alert_table = Table(title="[bold]告警详情[/bold]", box=box.ROUNDED)
        alert_table.add_column("时间", style="cyan")
        alert_table.add_column("传感器", style="yellow")
        alert_table.add_column("级别", style="red")
        alert_table.add_column("温度", style="green")
        alert_table.add_column("消息", style="white")

        for alert in alerts[:50]:  # 最多显示 50 条
            level_color = {
                'info': '[blue]INFO[/blue]',
                'warning': '[yellow]WARNING[/yellow]',
                'critical': '[red]CRITICAL[/red]',
            }.get(alert.level, alert.level)

            alert_table.add_row(
                alert.timestamp.strftime('%Y-%m-%d %H:%M'),
                alert.sensor_id,
                level_color,
                f"{alert.temperature:.1f}°C",
                alert.message[:50],
            )

        console.print(alert_table)

        if len(alerts) > 50:
            console.print(f"\n[dim]... 还有 {len(alerts) - 50} 条告警未显示[/dim]")
    else:
        console.print("[green]未检测到告警[/green]")


def output_json(args, df, alerts, ewma_results):
    """JSON 输出"""
    engine = AlertEngine()
    summary = engine.get_alert_summary(alerts)

    result = {
        'timestamp': datetime.now().isoformat(),
        'data_file': args.input,
        'record_count': len(df),
        'sensor_count': df['sensor_id'].nunique(),
        'alert_summary': {
            'total': summary['total'],
            'info': summary['info'],
            'warning': summary['warning'],
            'critical': summary['critical'],
        },
        'alerts': [
            {
                'timestamp': a.timestamp.isoformat(),
                'sensor_id': a.sensor_id,
                'level': a.level,
                'temperature': round(a.temperature, 2),
                'message': a.message,
            }
            for a in alerts
        ],
        'ewma_results': {
            sensor_id: {
                'ucl': round(result.ucl, 2),
                'lcl': round(result.lcl, 2),
                'target': round(result.target, 2),
                'anomaly_count': len(result.anomaly_indices),
            }
            for sensor_id, result in ewma_results.items()
        },
    }

    # 输出到文件或 stdout
    if args.json_output:
        output_path = Path(args.json_output)
        output_path.write_text(json.dumps(result, indent=2, ensure_ascii=False))
        console.print(f"[green]JSON 结果已保存到: {args.json_output}[/green]")
    else:
        print(json.dumps(result, indent=2, ensure_ascii=False))


def generate_sample_data(args):
    """生成示例数据"""
    console.print("[cyan]生成示例数据...[/cyan]")

    sim = TemperatureSimulator()

    if args.scenario == 'normal':
        df = sim.generate_readings(days=7, sensors=[
            ("HW_001", "hot"), ("HW_002", "hot"),
            ("CW_001", "cold"), ("CW_002", "cold"),
        ])
    elif args.scenario == 'drift':
        df = sim.generate_readings(days=7, sensors=[
            ("HW_001", "hot"), ("HW_002", "hot"),
            ("CW_001", "cold"), ("CW_002", "cold"),
        ], include_drift=True, drift_day=3)
    elif args.scenario == 'fault':
        df = sim.generate_readings(days=7, sensors=[
            ("HW_001", "hot"), ("HW_002", "hot"),
            ("CW_001", "cold"), ("CW_002", "cold"),
        ], include_fault=True, fault_day=4)
    else:
        console.print("[red]未知场景: {args.scenario}[/red]")
        sys.exit(1)

    output_path = Path(args.output)
    sim.save_to_csv(df, str(output_path))
    console.print(f"[green]示例数据已生成: {output_path} ({len(df)} 条记录)[/green]")


def main():
    """主入口"""
    parser = argparse.ArgumentParser(
        description="退伍军人症水温先行预警系统 - CLI 分析工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    subparsers = parser.add_subparsers(dest='command', help='命令')

    # analyze 命令
    analyze_parser = subparsers.add_parser('analyze', help='分析温度数据')
    analyze_parser.add_argument('--input', '-i', required=True, help='输入 CSV 文件路径')
    analyze_parser.add_argument('--lambda', type=float, default=0.2, dest='lambda_param', help='EWMA 平滑系数 (默认 0.2)')
    analyze_parser.add_argument('--l-limit', type=float, default=2.5, dest='l_limit', help='控制限系数 (默认 2.5)')
    analyze_parser.add_argument('--target-cold', type=float, default=20.0, dest='target_cold', help='冷水系统目标温度 (默认 20°C)')
    analyze_parser.add_argument('--target-hot', type=float, default=50.0, dest='target_hot', help='热水系统目标温度 (默认 50°C)')
    analyze_parser.add_argument('--severity-filter', choices=['info', 'warning', 'critical', 'all'], default='all', dest='severity_filter', help='告警级别过滤')
    analyze_parser.add_argument('--sensor-filter', dest='sensor_filter', help='传感器 ID 过滤（逗号分隔）')
    analyze_parser.add_argument('--output-format', choices=['text', 'json'], default='text', dest='output_format', help='输出格式')
    analyze_parser.add_argument('--json-output', dest='json_output', help='JSON 输出文件路径')
    analyze_parser.set_defaults(func=run_analysis)

    # generate 命令
    generate_parser = subparsers.add_parser('generate', help='生成示例数据')
    generate_parser.add_argument('--scenario', choices=['normal', 'drift', 'fault'], default='normal', help='场景类型')
    generate_parser.add_argument('--output', '-o', default='data/sample_readings.csv', help='输出文件路径')
    generate_parser.set_defaults(func=generate_sample_data)

    args = parser.parse_args()

    if args.command is None:
        parser.print_help()
        sys.exit(0)

    args.func(args)


if __name__ == "__main__":
    main()