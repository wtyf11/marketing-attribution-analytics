"""单元测试：渠道分析"""
import pytest
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from attribution_analysis.data_generator import MarketingDataGenerator
from attribution_analysis.channel_analysis import ChannelAnalyzer


class TestChannelAnalyzer:
    """渠道分析测试"""

    @pytest.fixture
    def sample_data(self):
        """生成测试数据"""
        generator = MarketingDataGenerator(seed=42)
        return generator.run(n_users=100, n_days=30, conversion_rate=0.2)

    def test_calculate_basic_metrics(self, sample_data):
        """测试基础指标计算"""
        analyzer = ChannelAnalyzer(sample_data['touchpoints'], sample_data['spend'])
        metrics = analyzer.calculate_basic_metrics()
        assert isinstance(metrics, pd.DataFrame)
        assert 'channel' in metrics.columns
        assert 'roas' in metrics.columns
        assert 'cpa' in metrics.columns

    def test_analyze_funnel(self, sample_data):
        """测试漏斗分析"""
        analyzer = ChannelAnalyzer(sample_data['touchpoints'], sample_data['spend'])
        funnel = analyzer.analyze_funnel()
        assert isinstance(funnel, dict)
        assert 'impressions' in funnel
        assert 'clicks' in funnel
        assert 'converted_users' in funnel

    def test_optimize_budget(self, sample_data):
        """测试预算优化"""
        analyzer = ChannelAnalyzer(sample_data['touchpoints'], sample_data['spend'])
        optimization = analyzer.optimize_budget(target_roas=2.0)
        assert isinstance(optimization, dict)
        assert 'recommendations' in optimization
        assert 'current_allocation' in optimization

    def test_get_summary(self, sample_data):
        """测试摘要生成"""
        analyzer = ChannelAnalyzer(sample_data['touchpoints'], sample_data['spend'])
        summary = analyzer.get_summary()
        assert isinstance(summary, dict)
        assert 'total_spend' in summary
        assert 'total_revenue' in summary
        assert 'overall_roas' in summary


import pandas as pd
