"""
渠道效果分析与 ROI 计算模块

功能：
1. 渠道基础指标计算（CTR、CVR、CPA、ROAS）
2. 渠道效率对比分析
3. 预算优化建议
4. 营销漏斗分析
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Tuple


class ChannelAnalyzer:
    """渠道效果分析器"""

    def __init__(self, touchpoints_df: pd.DataFrame, spend_df: pd.DataFrame):
        """
        初始化渠道分析器

        参数:
            touchpoints_df: 用户触点数据
            spend_df: 渠道投放数据
        """
        self.touchpoints = touchpoints_df
        self.spend = spend_df
        self.channels = touchpoints_df['channel'].unique()

    def calculate_basic_metrics(self) -> pd.DataFrame:
        """
        计算渠道基础指标

        返回:
            DataFrame: 渠道基础指标
        """
        # 触点数据聚合
        touch_agg = self.touchpoints.groupby('channel').agg({
            'touchpoint_id': 'count',  # 触点数
            'is_conversion': 'sum',  # 转化数
            'revenue': 'sum',  # 收入
            'user_id': 'nunique',  # 触达用户数
        }).reset_index()
        touch_agg.columns = ['channel', 'touchpoints', 'conversions', 'revenue', 'reach_users']

        # 投放数据聚合
        spend_agg = self.spend.groupby('channel').agg({
            'spend': 'sum',  # 总花费
            'clicks': 'sum',  # 点击数
            'impressions': 'sum',  # 曝光数
        }).reset_index()

        # 合并
        metrics = touch_agg.merge(spend_agg, on='channel', how='outer').fillna(0)

        # 计算衍生指标
        metrics['ctr'] = metrics['clicks'] / metrics['impressions']  # 点击率
        metrics['cvr'] = metrics['conversions'] / metrics['clicks']  # 转化率
        metrics['cpa'] = metrics['spend'] / metrics['conversions']  # 获客成本
        metrics['cpa'] = metrics['cpa'].replace([np.inf, -np.inf], 0)

        metrics['roas'] = metrics['revenue'] / metrics['spend']  # 广告支出回报率
        metrics['roas'] = metrics['roas'].replace([np.inf, -np.inf], 0)

        metrics['avg_order_value'] = metrics['revenue'] / metrics['conversions']  # 平均订单价值
        metrics['avg_order_value'] = metrics['avg_order_value'].replace([np.inf, -np.inf], 0)

        # 毛利率假设 50%
        profit_margin = 0.5
        metrics['profit'] = metrics['revenue'] * profit_margin
        metrics['net_profit'] = metrics['profit'] - metrics['spend']
        metrics['roi'] = metrics['net_profit'] / metrics['spend']  # 投资回报率
        metrics['roi'] = metrics['roi'].replace([np.inf, -np.inf], 0)

        return metrics

    def calculate_channel_contribution(self) -> pd.DataFrame:
        """
        计算渠道贡献度

        返回:
            DataFrame: 渠道贡献度
        """
        # 按渠道统计转化用户
        converted = self.touchpoints[self.touchpoints['is_conversion'] == True]

        # 计算首次和末次触点贡献
        first_touch = converted[converted['touch_order'] == 1]['channel'].value_counts()
        last_touch = converted[converted['touch_order'] == converted['path_length']]['channel'].value_counts()

        total_conversions = converted['user_id'].nunique()

        contribution = pd.DataFrame({
            'first_touch_count': first_touch,
            'last_touch_count': last_touch,
        }).fillna(0)

        contribution['first_touch_rate'] = contribution['first_touch_count'] / total_conversions
        contribution['last_touch_rate'] = contribution['last_touch_count'] / total_conversions

        # 计算中间触点
        mid_touch = converted[
            (converted['touch_order'] > 1) &
            (converted['touch_order'] < converted['path_length'])
        ]['channel'].value_counts()
        contribution['mid_touch_count'] = mid_touch
        contribution['mid_touch_count'] = contribution['mid_touch_count'].fillna(0)
        contribution['mid_touch_rate'] = contribution['mid_touch_count'] / total_conversions

        return contribution

    def analyze_funnel(self) -> Dict:
        """
        分析营销漏斗

        返回:
            dict: 漏斗分析结果
        """
        funnel = {}

        # 曝光
        funnel['impressions'] = self.spend['impressions'].sum()

        # 点击
        funnel['clicks'] = self.spend['clicks'].sum()

        # 触点
        funnel['touchpoints'] = len(self.touchpoints)

        # 触达用户
        funnel['reach_users'] = self.touchpoints['user_id'].nunique()

        # 转化用户
        funnel['converted_users'] = self.touchpoints[self.touchpoints['is_conversion'] == True]['user_id'].nunique()

        # 计算转化率
        funnel['ctr'] = funnel['clicks'] / funnel['impressions']  # 点击率
        funnel['click_to_reach'] = funnel['reach_users'] / funnel['clicks']  # 点击到触达
        funnel['reach_to_convert'] = funnel['converted_users'] / funnel['reach_users']  # 触达到转化
        funnel['overall_cv_rate'] = funnel['converted_users'] / funnel['impressions']  # 整体转化率

        # 按渠道分析漏斗
        channel_funnel = []
        for channel in self.channels:
            ch_data = self.spend[self.spend['channel'] == channel]
            ch_touch = self.touchpoints[self.touchpoints['channel'] == channel]

            channel_funnel.append({
                'channel': channel,
                'impressions': ch_data['impressions'].sum(),
                'clicks': ch_data['clicks'].sum(),
                'touchpoints': len(ch_touch),
                'reach_users': ch_touch['user_id'].nunique(),
                'conversions': ch_touch['is_conversion'].sum(),
            })

        funnel['by_channel'] = pd.DataFrame(channel_funnel)

        return funnel

    def optimize_budget(self, target_roas: float = 3.0) -> Dict:
        """
        预算优化建议

        参数:
            target_roas: 目标 ROAS

        返回:
            dict: 优化建议
        """
        metrics = self.calculate_basic_metrics()
        recommendations = []

        # 按 ROAS 排序
        sorted_metrics = metrics.sort_values('roas', ascending=False)

        total_budget = metrics['spend'].sum()
        current_allocation = {}

        for _, row in metrics.iterrows():
            if row['spend'] > 0:
                current_allocation[row['channel']] = {
                    'spend': row['spend'],
                    'pct': row['spend'] / total_budget,
                    'roas': row['roas'],
                    'cvr': row['cvr'],
                }

        # 生成建议
        high_roas_channels = metrics[metrics['roas'] >= target_roas]['channel'].tolist()
        low_roas_channels = metrics[metrics['roas'] < target_roas]['channel'].tolist()

        if high_roas_channels:
            recommendations.append({
                'type': 'increase',
                'channels': high_roas_channels,
                'reason': f'这些渠道 ROAS >= {target_roas}，表现优秀，建议增加预算',
            })

        if low_roas_channels:
            recommendations.append({
                'type': 'decrease',
                'channels': low_roas_channels,
                'reason': f'这些渠道 ROAS < {target_roas}，表现不佳，建议优化或减少预算',
            })

        # 计算最优分配（简化版：按 ROAS 比例分配）
        good_channels = metrics[metrics['roas'] >= target_roas]
        if len(good_channels) > 0:
            total_good_roas = good_channels['roas'].sum()
            optimal_allocation = {}
            for _, row in good_channels.iterrows():
                optimal_pct = row['roas'] / total_good_roas
                optimal_allocation[row['channel']] = {
                    'current_pct': row['spend'] / total_budget,
                    'optimal_pct': optimal_pct,
                    'suggested_spend': total_budget * optimal_pct,
                    'change': total_budget * (optimal_pct - row['spend'] / total_budget),
                }
        else:
            optimal_allocation = {}

        return {
            'total_budget': total_budget,
            'current_allocation': current_allocation,
            'optimal_allocation': optimal_allocation,
            'recommendations': recommendations,
        }

    def calculate_lift_analysis(self) -> Dict:
        """
        计算渠道提升分析

        返回:
            dict: 提升分析结果
        """
        metrics = self.calculate_basic_metrics()

        # 计算各渠道相对于平均的提升
        avg_cvr = metrics['cvr'].mean()
        avg_roas = metrics['roas'].mean()

        lift_analysis = []
        for _, row in metrics.iterrows():
            if row['clicks'] > 0:
                lift_analysis.append({
                    'channel': row['channel'],
                    'cvr_vs_avg': (row['cvr'] - avg_cvr) / avg_cvr if avg_cvr > 0 else 0,
                    'roas_vs_avg': (row['roas'] - avg_roas) / avg_roas if avg_roas > 0 else 0,
                    'cvr_lift': row['cvr'] - avg_cvr,
                    'roas_lift': row['roas'] - avg_roas,
                })

        return pd.DataFrame(lift_analysis)

    def get_summary(self) -> Dict:
        """
        获取分析摘要

        返回:
            dict: 分析摘要
        """
        metrics = self.calculate_basic_metrics()
        funnel = self.analyze_funnel()
        contribution = self.calculate_channel_contribution()
        lift = self.calculate_lift_analysis()

        # 找出最佳和最差渠道
        best_roas_channel = metrics.loc[metrics['roas'].idxmax()]
        worst_roas_channel = metrics.loc[metrics['roas'].idxmin()]

        # 计算总花费和总收入
        total_spend = metrics['spend'].sum()
        total_revenue = metrics['revenue'].sum()
        total_conversions = metrics['conversions'].sum()

        summary = {
            'total_spend': total_spend,
            'total_revenue': total_revenue,
            'total_conversions': total_conversions,
            'overall_roas': total_revenue / total_spend if total_spend > 0 else 0,
            'overall_cpa': total_spend / total_conversions if total_conversions > 0 else 0,
            'best_channel': {
                'name': best_roas_channel['channel'],
                'roas': best_roas_channel['roas'],
                'cvr': best_roas_channel['cvr'],
            },
            'worst_channel': {
                'name': worst_roas_channel['channel'],
                'roas': worst_roas_channel['roas'],
                'cvr': worst_roas_channel['cvr'],
            },
            'funnel_metrics': {
                'impressions': funnel['impressions'],
                'clicks': funnel['clicks'],
                'reach_users': funnel['reach_users'],
                'conversions': funnel['converted_users'],
                'ctr': funnel['ctr'],
                'overall_cv_rate': funnel['overall_cv_rate'],
            },
        }

        return summary


if __name__ == '__main__':
    from .data_generator import MarketingDataGenerator

    generator = MarketingDataGenerator(seed=42)
    data = generator.run(n_users=1000, n_days=30)

    analyzer = ChannelAnalyzer(data['touchpoints'], data['spend'])
    metrics = analyzer.calculate_basic_metrics()
    print("\n渠道基础指标：")
    print(metrics[['channel', 'spend', 'revenue', 'roas', 'cpa', 'roi']])
