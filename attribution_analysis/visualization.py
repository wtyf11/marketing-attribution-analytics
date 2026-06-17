"""
可视化模块：生成营销归因分析图表

图表类型：
1. 归因模型对比柱状图
2. 渠道贡献桑基图
3. ROI 热力图
4. 漏斗转化图
5. 时序趋势图
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib
matplotlib.use('Agg')  # 使用非交互式后端
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import os
from typing import Dict, Optional


class AttributionVisualizer:
    """归因分析可视化器"""

    def __init__(self, output_dir: str = 'reports/charts'):
        """
        初始化可视化器

        参数:
            output_dir: 图表输出目录
        """
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)

        # 设置 matplotlib 中文支持
        plt.rcParams['font.sans-serif'] = ['SimHei', 'DejaVu Sans', 'Arial Unicode MS']
        plt.rcParams['axes.unicode_minus'] = False

    def plot_attribution_comparison(self, attribution_results: Dict[str, pd.Series],
                                   save_path: Optional[str] = None) -> go.Figure:
        """
        绘制归因模型对比图

        参数:
            attribution_results: 归因结果字典
            save_path: 保存路径

        返回:
            Figure: Plotly 图表对象
        """
        # 转换为 DataFrame
        df = pd.DataFrame(attribution_results).fillna(0)

        # 转置使渠道为索引
        df = df.T

        fig = go.Figure()

        for channel in df.columns:
            fig.add_trace(go.Bar(
                name=channel,
                x=df.index,
                y=df[channel],
                text=[f'{v:.1%}' for v in df[channel]],
                textposition='auto',
            ))

        fig.update_layout(
            title='归因模型对比：各渠道贡献占比',
            xaxis_title='归因模型',
            yaxis_title='贡献占比',
            barmode='group',
            height=500,
            template='plotly_white',
        )

        if save_path:
            try:
                fig.write_image(save_path)
            except Exception as e:
                print(f"  Warning: Could not save image to {save_path}: {e}")

        return fig

    def plot_sankey_diagram(self, touchpoints_df: pd.DataFrame,
                           save_path: Optional[str] = None) -> go.Figure:
        """
        绘制桑基图：用户路径流向

        参数:
            touchpoints_df: 触点数据
            save_path: 保存路径

        返回:
            Figure: Plotly 图表对象
        """
        # 获取转化用户的路径
        converted = touchpoints_df[touchpoints_df['is_conversion'] == True]
        journeys = converted.groupby('user_id', group_keys=False).apply(
            lambda x: ' > '.join(x.sort_values('touch_order')['channel'].tolist()),
            include_groups=False
        ).value_counts().head(10)

        # 构建桑基图数据
        labels = []
        sources = []
        targets = []
        values = []

        # 添加起始节点
        for journey, count in journeys.items():
            channels = journey.split(' > ')
            for ch in channels:
                if ch not in labels:
                    labels.append(ch)

            # 添加边
            for i in range(len(channels) - 1):
                src_idx = labels.index(channels[i])
                tgt_idx = labels.index(channels[i + 1])
                sources.append(src_idx)
                targets.append(tgt_idx)
                values.append(count)

        # 添加结束节点
        if 'Conversion' not in labels:
            labels.append('Conversion')
        conv_idx = labels.index('Conversion')

        for journey, count in journeys.items():
            channels = journey.split(' > ')
            src_idx = labels.index(channels[-1])
            sources.append(src_idx)
            targets.append(conv_idx)
            values.append(count)

        fig = go.Figure(data=[go.Sankey(
            node=dict(
                pad=15,
                thickness=20,
                line=dict(color='black', width=0.5),
                label=labels,
                color='blue',
            ),
            link=dict(
                source=sources,
                target=targets,
                value=values,
            ),
        )])

        fig.update_layout(
            title='用户转化路径桑基图（Top 10 路径）',
            height=500,
        )

        if save_path:
            try:
                fig.write_image(save_path)
            except Exception as e:
                print(f"  Warning: Could not save image to {save_path}: {e}")

        return fig

    def plot_channel_metrics_heatmap(self, metrics_df: pd.DataFrame,
                                     save_path: Optional[str] = None) -> go.Figure:
        """
        绘制渠道指标热力图

        参数:
            metrics_df: 渠道指标数据
            save_path: 保存路径

        返回:
            Figure: Plotly 图表对象
        """
        # 选择关键指标
        key_metrics = ['roas', 'cvr', 'ctr', 'roi']
        available_metrics = [m for m in key_metrics if m in metrics_df.columns]

        if not available_metrics:
            available_metrics = metrics_df.select_dtypes(include=[np.number]).columns[:4].tolist()

        # 提取渠道和指标
        df = metrics_df.set_index('channel')[available_metrics].fillna(0)

        # 归一化（用于热力图显示）
        df_normalized = df.apply(lambda x: (x - x.min()) / (x.max() - x.min() + 1e-10), axis=0)

        fig = go.Figure(data=go.Heatmap(
            z=df_normalized.values,
            x=df.columns,
            y=df.index,
            colorscale='RdYlGn',
            text=df.values,
            texttemplate='%{text:.2f}',
            textfont={"size": 10},
        ))

        fig.update_layout(
            title='渠道关键指标热力图（归一化）',
            height=400,
            xaxis_title='指标',
            yaxis_title='渠道',
        )

        if save_path:
            try:
                fig.write_image(save_path)
            except Exception as e:
                print(f"  Warning: Could not save image to {save_path}: {e}")

        return fig

    def plot_funnel(self, funnel_data: Dict, save_path: Optional[str] = None) -> go.Figure:
        """
        绘制营销漏斗图

        参数:
            funnel_data: 漏斗数据
            save_path: 保存路径

        返回:
            Figure: Plotly 图表对象
        """
        stages = ['曝光', '点击', '触达用户', '转化用户']
        values = [
            funnel_data['impressions'],
            funnel_data['clicks'],
            funnel_data['reach_users'],
            funnel_data['converted_users'],
        ]

        fig = go.Figure(go.Funnel(
            name='营销漏斗',
            y=stages,
            x=values,
            textinfo='value+percent initial',
            marker=dict(color=['#3498db', '#2ecc71', '#f1c40f', '#e74c3c']),
        ))

        fig.update_layout(
            title='营销漏斗转化分析',
            height=400,
        )

        if save_path:
            try:
                fig.write_image(save_path)
            except Exception as e:
                print(f"  Warning: Could not save image to {save_path}: {e}")

        return fig

    def plot_roas_comparison(self, metrics_df: pd.DataFrame,
                             save_path: Optional[str] = None) -> go.Figure:
        """
        绘制 ROAS 对比图

        参数:
            metrics_df: 渠道指标数据
            save_path: 保存路径

        返回:
            Figure: Plotly 图表对象
        """
        if 'roas' not in metrics_df.columns:
            return None

        df = metrics_df.sort_values('roas', ascending=True)

        colors = ['#e74c3c' if roas < 1 else '#2ecc71' for roas in df['roas']]

        fig = go.Figure(go.Bar(
            x=df['roas'],
            y=df['channel'],
            orientation='h',
            marker_color=colors,
            text=[f'{roas:.2f}x' for roas in df['roas']],
            textposition='outside',
        ))

        # 添加目标线
        fig.add_vline(x=1.0, line_dash='dash', line_color='gray', annotation_text='盈亏平衡')

        fig.update_layout(
            title='各渠道 ROAS 对比',
            xaxis_title='ROAS（广告支出回报率）',
            yaxis_title='渠道',
            height=400,
        )

        if save_path:
            try:
                fig.write_image(save_path)
            except Exception as e:
                print(f"  Warning: Could not save image to {save_path}: {e}")

        return fig

    def plot_time_series(self, spend_df: pd.DataFrame,
                         save_path: Optional[str] = None) -> go.Figure:
        """
        绘制渠道时序趋势图

        参数:
            spend_df: 投放数据
            save_path: 保存路径

        返回:
            Figure: Plotly 图表对象
        """
        spend_df = spend_df.copy()
        spend_df['date'] = pd.to_datetime(spend_df['date'])

        # 按日期和渠道聚合
        daily = spend_df.groupby(['date', 'channel']).agg({
            'spend': 'sum',
            'conversions': 'sum',
            'revenue': 'sum',
        }).reset_index()

        fig = make_subplots(rows=2, cols=1, shared_xaxes=True,
                           vertical_spacing=0.1,
                           subplot_titles=('每日花费趋势', '每日转化趋势'))

        for channel in daily['channel'].unique():
            ch_data = daily[daily['channel'] == channel]

            fig.add_trace(
                go.Scatter(x=ch_data['date'], y=ch_data['spend'],
                          mode='lines', name=f'{channel} 花费'),
                row=1, col=1
            )

            fig.add_trace(
                go.Scatter(x=ch_data['date'], y=ch_data['conversions'],
                          mode='lines', name=f'{channel} 转化', showlegend=False),
                row=2, col=1
            )

        fig.update_layout(
            title='渠道投放时序趋势',
            height=600,
            template='plotly_white',
        )

        if save_path:
            try:
                fig.write_image(save_path)
            except Exception as e:
                print(f"  Warning: Could not save image to {save_path}: {e}")

        return fig

    def plot_attribution_by_position(self, touchpoints_df: pd.DataFrame,
                                    save_path: Optional[str] = None) -> go.Figure:
        """
        绘制归因位置分布图

        参数:
            touchpoints_df: 触点数据
            save_path: 保存路径

        返回:
            Figure: Plotly 图表对象
        """
        converted = touchpoints_df[touchpoints_df['is_conversion'] == True]

        # 按渠道和位置统计
        position_data = converted.groupby(['channel', 'touch_order']).size().reset_index(name='count')

        fig = px.bar(
            position_data,
            x='channel',
            y='count',
            color='touch_order',
            title='转化归因位置分布',
            labels={'count': '触点数量', 'channel': '渠道', 'touch_order': '触点顺序'},
            barmode='group',
        )

        fig.update_layout(height=400)

        if save_path:
            try:
                fig.write_image(save_path)
            except Exception as e:
                print(f"  Warning: Could not save image to {save_path}: {e}")

        return fig

    def plot_budget_allocation(self, metrics_df: pd.DataFrame,
                               save_path: Optional[str] = None) -> go.Figure:
        """
        绘制预算分配饼图

        参数:
            metrics_df: 渠道指标数据
            save_path: 保存路径

        返回:
            Figure: Plotly 图表对象
        """
        if 'spend' not in metrics_df.columns:
            return None

        df = metrics_df.sort_values('spend', ascending=False)

        fig = go.Figure(data=[go.Pie(
            labels=df['channel'],
            values=df['spend'],
            hole=0.4,
            textinfo='label+percent',
            marker=dict(colors=px.colors.qualitative.Set3),
        )])

        fig.update_layout(
            title='预算分配占比',
            height=400,
        )

        if save_path:
            try:
                fig.write_image(save_path)
            except Exception as e:
                print(f"  Warning: Could not save image to {save_path}: {e}")

        return fig

    def generate_all_charts(self, attribution_results: Dict,
                           metrics_df: pd.DataFrame,
                           funnel_data: Dict,
                           touchpoints_df: pd.DataFrame,
                           spend_df: pd.DataFrame) -> Dict[str, str]:
        """
        生成所有图表

        参数:
            attribution_results: 归因结果
            metrics_df: 渠道指标
            funnel_data: 漏斗数据
            touchpoints_df: 触点数据
            spend_df: 投放数据

        返回:
            dict: 图表文件路径
        """
        chart_paths = {}

        # 1. 归因模型对比
        path = os.path.join(self.output_dir, '01_attribution_comparison.png')
        self.plot_attribution_comparison(attribution_results, path)
        chart_paths['attribution_comparison'] = path

        # 2. 桑基图
        path = os.path.join(self.output_dir, '02_sankey_diagram.png')
        self.plot_sankey_diagram(touchpoints_df, path)
        chart_paths['sankey'] = path

        # 3. 热力图
        path = os.path.join(self.output_dir, '03_channel_heatmap.png')
        self.plot_channel_metrics_heatmap(metrics_df, path)
        chart_paths['heatmap'] = path

        # 4. 漏斗图
        path = os.path.join(self.output_dir, '04_funnel.png')
        self.plot_funnel(funnel_data, path)
        chart_paths['funnel'] = path

        # 5. ROAS 对比
        path = os.path.join(self.output_dir, '05_roas_comparison.png')
        self.plot_roas_comparison(metrics_df, path)
        chart_paths['roas'] = path

        # 6. 时序趋势
        path = os.path.join(self.output_dir, '06_time_series.png')
        self.plot_time_series(spend_df, path)
        chart_paths['time_series'] = path

        # 7. 归因位置分布
        path = os.path.join(self.output_dir, '07_position_distribution.png')
        self.plot_attribution_by_position(touchpoints_df, path)
        chart_paths['position'] = path

        # 8. 预算分配
        path = os.path.join(self.output_dir, '08_budget_allocation.png')
        self.plot_budget_allocation(metrics_df, path)
        chart_paths['budget'] = path

        return chart_paths


if __name__ == '__main__':
    from .data_generator import MarketingDataGenerator

    generator = MarketingDataGenerator(seed=42)
    data = generator.run(n_users=1000, n_days=30)

    from .attribution_models import AttributionModels
    from .channel_analysis import ChannelAnalyzer

    models = AttributionModels(data['touchpoints'])
    attribution_results = models.run_all_models()

    analyzer = ChannelAnalyzer(data['touchpoints'], data['spend'])
    metrics_df = analyzer.calculate_basic_metrics()
    funnel_data = analyzer.analyze_funnel()

    visualizer = AttributionVisualizer()
    charts = visualizer.generate_all_charts(
        attribution_results, metrics_df, funnel_data,
        data['touchpoints'], data['spend']
    )

    print("\n生成的图表：")
    for name, path in charts.items():
        print(f"  - {name}: {path}")
