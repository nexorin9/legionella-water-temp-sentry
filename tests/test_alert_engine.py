"""
告警引擎单元测试
"""

import pytest
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from src.alert_engine import Alert, AlertRule, AlertEngine


class TestAlertRule:
    """告警规则测试"""

    def test_low_temperature(self):
        """测试低温告警"""
        rule = AlertRule()
        assert rule.evaluate_temperature(15.0) == 'info'
        assert rule.evaluate_temperature(19.9) == 'info'
        assert rule.evaluate_temperature(20.0) == 'warning'  # 边界

    def test_danger_zone(self):
        """测试危险区间告警"""
        rule = AlertRule()
        assert rule.evaluate_temperature(20.0) == 'warning'
        assert rule.evaluate_temperature(25.0) == 'warning'
        assert rule.evaluate_temperature(35.0) == 'warning'
        assert rule.evaluate_temperature(44.9) == 'warning'
        assert rule.evaluate_temperature(45.1) == 'critical'  # 边界：略高于阈值才为 critical

    def test_high_temperature(self):
        """测试高温告警"""
        rule = AlertRule()
        assert rule.evaluate_temperature(45.1) == 'critical'
        assert rule.evaluate_temperature(50.0) == 'critical'
        assert rule.evaluate_temperature(55.0) == 'critical'

    def test_custom_thresholds(self):
        """测试自定义阈值"""
        rule = AlertRule(danger_zone_min=25.0, danger_zone_max=50.0)
        assert rule.evaluate_temperature(24.0) == 'info'
        assert rule.evaluate_temperature(25.0) == 'warning'
        assert rule.evaluate_temperature(50.1) == 'critical'  # 边界：略高于阈值才为 critical
        assert rule.evaluate_temperature(51.0) == 'critical'

    def test_get_message(self):
        """测试告警消息生成"""
        rule = AlertRule()
        msg = rule.get_message('info', 15.0)
        assert '低温' in msg
        assert '15.0' in msg

        msg = rule.get_message('warning', 30.0)
        assert '军团菌' in msg
        assert '30.0' in msg

        msg = rule.get_message('critical', 50.0)
        assert '高温' in msg
        assert '50.0' in msg


class TestAlertEngine:
    """告警引擎测试"""

    def test_generate_alerts(self):
        """测试告警生成"""
        engine = AlertEngine()
        df = pd.DataFrame({
            'timestamp': [datetime.now()] * 5,
            'sensor_id': ['S1', 'S2', 'S3', 'S4', 'S5'],
            'temperature': [15.0, 22.0, 35.0, 48.0, 20.0],
        })

        alerts = engine.generate_alerts(df)

        assert len(alerts) == 5
        assert alerts[0].level == 'info'
        assert alerts[1].level == 'warning'
        assert alerts[2].level == 'warning'
        assert alerts[3].level == 'critical'
        assert alerts[4].level == 'warning'

    def test_filter_alerts_by_level(self):
        """测试按级别过滤"""
        engine = AlertEngine()
        df = pd.DataFrame({
            'timestamp': [datetime.now()] * 3,
            'sensor_id': ['S1', 'S2', 'S3'],
            'temperature': [15.0, 30.0, 50.0],
        })

        alerts = engine.generate_alerts(df)
        critical_alerts = engine.filter_alerts(alerts, level='critical')

        assert len(critical_alerts) == 1
        assert critical_alerts[0].level == 'critical'

    def test_filter_alerts_by_sensor(self):
        """测试按传感器过滤"""
        engine = AlertEngine()
        df = pd.DataFrame({
            'timestamp': [datetime.now()] * 3,
            'sensor_id': ['S1', 'S2', 'S3'],
            'temperature': [30.0, 35.0, 40.0],
        })

        alerts = engine.generate_alerts(df)
        filtered = engine.filter_alerts(alerts, sensor_ids=['S1', 'S3'])

        assert len(filtered) == 2
        assert all(a.sensor_id in ['S1', 'S3'] for a in filtered)

    def test_get_alert_summary(self):
        """测试告警汇总"""
        engine = AlertEngine()
        df = pd.DataFrame({
            'timestamp': [datetime.now()] * 5,
            'sensor_id': ['S1', 'S2', 'S1', 'S2', 'S3'],
            'temperature': [15.0, 22.0, 35.0, 48.0, 20.0],
        })

        alerts = engine.generate_alerts(df)
        summary = engine.get_alert_summary(alerts)

        assert summary['total'] == 5
        assert summary['info'] == 1
        assert summary['warning'] == 3
        assert summary['critical'] == 1
        assert 'S1' in summary['sensors']
        assert 'S2' in summary['sensors']
        assert 'S3' in summary['sensors']

    def test_alerts_to_dataframe(self):
        """测试告警转 DataFrame"""
        engine = AlertEngine()
        df = pd.DataFrame({
            'timestamp': [datetime.now()],
            'sensor_id': ['S1'],
            'temperature': [30.0],
        })

        alerts = engine.generate_alerts(df)
        result = engine.alerts_to_dataframe(alerts)

        assert len(result) == 1
        assert 'level' in result.columns
        assert 'temperature' in result.columns

    def test_empty_data(self):
        """测试空数据"""
        engine = AlertEngine()
        df = pd.DataFrame(columns=['timestamp', 'sensor_id', 'temperature'])

        alerts = engine.generate_alerts(df)
        assert len(alerts) == 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])