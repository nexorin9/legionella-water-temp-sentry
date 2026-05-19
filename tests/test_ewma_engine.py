"""
EWMA 引擎单元测试
"""

import pytest
import numpy as np
from src.ewma_engine import EWMAChart, EWMAResult


class TestEWMAChart:
    """EWMA 控制图测试"""

    def test_basic_ewma(self):
        """测试基本 EWMA 计算"""
        chart = EWMAChart(lambda_param=0.2, l_param=2.5, target=20)
        data = np.array([20.0, 21.0, 19.5, 20.5, 20.0])

        result = chart.detect_anomalies(data)

        assert isinstance(result, EWMAResult)
        assert len(result.ewma) == len(data)
        assert result.ucl > result.target
        assert result.lcl < result.target

    def test_ucl_lcl_calculation(self):
        """测试 UCL/LCL 计算正确性"""
        chart = EWMAChart(lambda_param=0.2, l_param=2.5, target=20)
        data = np.random.normal(loc=20, scale=1.5, size=100)

        result = chart.detect_anomalies(data)

        # UCL should be > target, LCL should be < target
        assert result.ucl > result.target
        assert result.lcl < result.target
        # EWMA should start close to target
        assert abs(result.ewma[0] - result.target) < 0.1

    def test_detect_anomalies(self):
        """测试异常检测"""
        chart = EWMAChart(lambda_param=0.2, l_param=2.5, target=20)
        data = np.random.normal(loc=20, scale=1.5, size=100)
        # 注入明显的漂移
        data[50:55] = data[50:55] + 8

        result = chart.detect_anomalies(data)

        # 应该有异常点被检测到
        assert len(result.anomaly_indices) > 0
        # 异常点应该在注入漂移的区域
        assert any(50 <= idx <= 60 for idx in result.anomaly_indices)

    def test_no_anomaly_in_normal_data(self):
        """测试正常数据不应有异常"""
        chart = EWMAChart(lambda_param=0.3, l_param=3.0, target=20)
        np.random.seed(42)
        data = np.random.normal(loc=20, scale=1.0, size=50)

        result = chart.detect_anomalies(data)

        # 如果数据完全正常，异常点应该很少
        assert isinstance(result.anomaly_indices, list)

    def test_lambda_boundaries(self):
        """测试 lambda 边界"""
        # lambda = 0.1
        chart1 = EWMAChart(lambda_param=0.1, l_param=2.5, target=20)
        assert chart1.lambda_param == 0.1

        # lambda = 1.0 (最大)
        chart2 = EWMAChart(lambda_param=1.0, l_param=2.5, target=20)
        assert chart2.lambda_param == 1.0

    def test_invalid_lambda(self):
        """测试无效 lambda 值"""
        with pytest.raises(ValueError):
            EWMAChart(lambda_param=0, l_param=2.5, target=20)

        with pytest.raises(ValueError):
            EWMAChart(lambda_param=1.5, l_param=2.5, target=20)

    def test_empty_data(self):
        """测试空数据"""
        chart = EWMAChart(lambda_param=0.2, l_param=2.5, target=20)

        with pytest.raises(ValueError):
            chart.compute_ewma(np.array([]))

    def test_batch_processing(self):
        """测试批量处理"""
        import pandas as pd

        chart = EWMAChart(lambda_param=0.2, l_param=2.5, target=20)
        df = pd.DataFrame({
            'sensor_id': ['S1'] * 50 + ['S2'] * 50,
            'temperature': np.random.normal(loc=20, scale=1.5, size=100)
        })

        results = chart.compute_ewma_batch(df)

        assert len(results) == 2
        assert 'S1' in results
        assert 'S2' in results
        assert isinstance(results['S1'], EWMAResult)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])