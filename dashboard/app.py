"""
Streamlit 交互看板：营销归因分析

功能：
1. 归因模型对比
2. 渠道效果分析
3. ROI 分析
4. 预算优化建议
"""

import streamlit as st
import pandas as pd
import sys
import os

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from attribution_analysis.data_generator import MarketingDataGenerator
from attribution_analysis.attribution_models import AttributionModels
from attribution_analysis.channel_analysis import ChannelAnalyzer
from attribution_analysis.visualization import AttributionVisualizer


@st.cache_data
def load_data(n_users=10000, n_days=90):
    """加载并缓存数据"""
    generator = MarketingDataGenerator(seed=42)
    data = generator.run(n_users=n_users, n_days=n_days,
                         conversion_rate=0.15, output_dir='data')
    return data


@st.cache_data
def run_analysis(data):
    """运行分析并缓存结果"""
    models = AttributionModels(data['touchpoints'])
    analyzer = ChannelAnalyzer(data['touchpoints'], data['spend'])
    visualizer = AttributionVisualizer()

    return {
        'models': models,
        'analyzer': analyzer,
        'visualizer': visualizer,
        'attribution_results': models.run_all_models(),
        'attribution_comparison': models.compare_models(),
        'attribution_insights': models.get_channel_insights(),
        'channel_metrics': analyzer.calculate_basic_metrics(),
        'funnel': analyzer.analyze_funnel(),
        'optimization': analyzer.optimize_budget(),
        'summary': analyzer.get_summary(),
    }


def main():
    st.set_page_config(
        page_title="营销归因分析看板",
        page_icon="📊",
        layout="wide"
    )

    st.title("📊 营销归因分析看板")
    st.markdown("基于多触点归因模型的渠道效果分析")

    # 侧边栏：参数设置
    st.sidebar.header("⚙️ 参数设置")
    n_users = st.sidebar.slider("用户数量", 1000, 50000, 10000, step=1000)
    n_days = st.sidebar.slider("数据天数", 30, 180, 90, step=10)

    # 加载数据
    with st.spinner("加载数据中..."):
        data = load_data(n_users, n_days)

    # 运行分析
    with st.spinner("运行分析中..."):
        results = run_analysis(data)

    # Tab 1: 执行摘要
    st.header("一、执行摘要")
    col1, col2, col3, col4 = st.columns(4)

    summary = results['summary']
    with col1:
        st.metric("总花费", f"¥{summary['total_spend']:,.0f}")
    with col2:
        st.metric("总收入", f"¥{summary['total_revenue']:,.0f}")
    with col3:
        st.metric("整体 ROAS", f"{summary['overall_roas']:.2f}x",
                  delta="✓" if summary['overall_roas'] > 1 else "✗")
    with col4:
        st.metric("整体 CPA", f"¥{summary['overall_cpa']:.2f}")

    # Tab 2: 归因模型对比
    st.header("二、归因模型对比")

    tab1, tab2, tab3 = st.tabs(["模型对比", "渠道贡献", "优化建议"])

    with tab1:
        st.subheader("6 种归因模型对比")
        comparison = results['attribution_comparison']
        st.dataframe(comparison, use_container_width=True)

        # 绘制柱状图
        fig = results['visualizer'].plot_attribution_comparison(results['attribution_results'])
        st.plotly_chart(fig, use_container_width=True)

    with tab2:
        st.subheader("各渠道在不同归因模型下的表现")
        comparison_t = comparison.T
        st.dataframe(comparison_t, use_container_width=True)

    with tab3:
        st.subheader("渠道优化建议")
        insights = results['attribution_insights']
        for i, rec in enumerate(insights['recommendations'], 1):
            st.info(f"{i}. {rec}")

    # Tab 3: 渠道效果
    st.header("三、渠道效果分析")

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("渠道关键指标")
        metrics = results['channel_metrics']
        display_cols = ['channel', 'spend', 'revenue', 'roas', 'cpa', 'cvr', 'roi']
        available_cols = [c for c in display_cols if c in metrics.columns]
        st.dataframe(metrics[available_cols], use_container_width=True)

    with col2:
        st.subheader("ROAS 对比")
        fig = results['visualizer'].plot_roas_comparison(metrics)
        if fig:
            st.plotly_chart(fig, use_container_width=True)

    # Tab 4: 漏斗分析
    st.header("四、营销漏斗")

    funnel = results['funnel']
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("整体漏斗")
        fm = funnel['funnel_metrics']
        funnel_data = {
            '阶段': ['曝光', '点击', '触达用户', '转化用户'],
            '数量': [fm['impressions'], fm['clicks'], fm['reach_users'], fm['conversions']],
            '转化率': [f"{fm['ctr']:.2%}", f"{fm['clicks']/fm['impressions']:.2%}",
                      f"{fm['reach_users']/fm['clicks']:.2%}", f"{fm['overall_cv_rate']:.4%}"]
        }
        st.dataframe(pd.DataFrame(funnel_data), use_container_width=True)

    with col2:
        st.subheader("漏斗可视化")
        fig = results['visualizer'].plot_funnel(funnel)
        st.plotly_chart(fig, use_container_width=True)

    # Tab 5: 预算优化
    st.header("五、预算优化建议")

    optimization = results['optimization']

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("预算分配现状")
        fig = results['visualizer'].plot_budget_allocation(results['channel_metrics'])
        if fig:
            st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.subheader("优化建议")
        for rec in optimization['recommendations']:
            if rec['type'] == 'increase':
                st.success(f"**增加预算** - {', '.join(rec['channels'])}\n\n{rec['reason']}")
            else:
                st.warning(f"**减少预算** - {', '.join(rec['channels'])}\n\n{rec['reason']}")

    # Tab 6: 时序趋势
    st.header("六、投放时序趋势")

    fig = results['visualizer'].plot_time_series(data['spend'])
    st.plotly_chart(fig, use_container_width=True)

    # 底部：数据下载
    st.header("七、数据导出")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.download_button(
            "下载触点数据 (CSV)",
            data['touchpoints'].to_csv(index=False).encode('utf-8'),
            "touchpoints.csv",
            "text/csv"
        )

    with col2:
        st.download_button(
            "下载渠道指标 (CSV)",
            results['channel_metrics'].to_csv(index=False).encode('utf-8'),
            "channel_metrics.csv",
            "text/csv"
        )

    with col3:
        st.download_button(
            "下载归因对比 (CSV)",
            results['attribution_comparison'].to_csv().encode('utf-8'),
            "attribution_comparison.csv",
            "text/csv"
        )


if __name__ == '__main__':
    main()
