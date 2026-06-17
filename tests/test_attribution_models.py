"""单元测试：归因模型"""
import pytest
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from attribution_analysis.data_generator import MarketingDataGenerator
from attribution_analysis.attribution_models import AttributionModels


class TestAttributionModels:
    """归因模型测试"""

    @pytest.fixture
    def sample_data(self):
        """生成测试数据"""
        generator = MarketingDataGenerator(seed=42)
        data = generator.run(n_users=100, n_days=30, conversion_rate=0.2)
        return data['touchpoints']

    def test_first_touch_attribution(self, sample_data):
        """测试首次触点归因"""
        models = AttributionModels(sample_data)
        result = models.first_touch_attribution()
        assert isinstance(result, pd.Series)
        assert result.sum() == 1.0  # 归一化
        assert len(result) > 0

    def test_last_touch_attribution(self, sample_data):
        """测试末次触点归因"""
        models = AttributionModels(sample_data)
        result = models.last_touch_attribution()
        assert isinstance(result, pd.Series)
        assert result.sum() == 1.0
        assert len(result) > 0

    def test_linear_attribution(self, sample_data):
        """测试线性归因"""
        models = AttributionModels(sample_data)
        result = models.linear_attribution()
        assert isinstance(result, pd.Series)
        assert abs(result.sum() - 1.0) < 0.01  # 归一化

    def test_time_decay_attribution(self, sample_data):
        """测试时间衰减归因"""
        models = AttributionModels(sample_data)
        result = models.time_decay_attribution()
        assert isinstance(result, pd.Series)
        assert result.sum() == 1.0

    def test_position_based_attribution(self, sample_data):
        """测试位置归因"""
        models = AttributionModels(sample_data)
        result = models.position_based_attribution()
        assert isinstance(result, pd.Series)
        assert result.sum() == 1.0

    def test_markov_chain_attribution(self, sample_data):
        """测试马尔可夫链归因"""
        models = AttributionModels(sample_data)
        result = models.markov_chain_attribution()
        assert isinstance(result, pd.Series)
        assert result.sum() == 1.0

    def test_run_all_models(self, sample_data):
        """测试运行所有模型"""
        models = AttributionModels(sample_data)
        results = models.run_all_models()
        assert isinstance(results, dict)
        assert len(results) == 6  # 6 种模型
        for model_name, result in results.items():
            assert isinstance(result, pd.Series)

    def test_compare_models(self, sample_data):
        """测试模型对比"""
        models = AttributionModels(sample_data)
        comparison = models.compare_models()
        assert isinstance(comparison, pd.DataFrame)
        assert 'Average' in comparison.columns


import pandas as pd
