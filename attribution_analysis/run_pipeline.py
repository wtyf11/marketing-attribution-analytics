"""
营销归因分析主流程脚本

运行步骤：
1. 数据生成
2. 归因模型计算
3. 渠道效果分析
4. 可视化
5. 生成业务报告
"""

import os
import sys
import json
import pandas as pd
from datetime import datetime

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from attribution_analysis.data_generator import MarketingDataGenerator
from attribution_analysis.attribution_models import AttributionModels
from attribution_analysis.channel_analysis import ChannelAnalyzer
from attribution_analysis.visualization import AttributionVisualizer
from attribution_analysis.sql_runner import SQLRunner


class AttributionPipeline:
    """营销归因分析流程"""

    def __init__(self, output_dir='reports'):
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)
        os.makedirs(os.path.join(output_dir, 'charts'), exist_ok=True)

        self.data = None
        self.models = None
        self.analyzer = None
        self.visualizer = None
        self.results = {}

    def run(self, n_users=10000, n_days=90, conversion_rate=0.15):
        """运行完整流程"""
        print("=" * 60)
        print("  营销归因分析项目")
        print("=" * 60)

        # 1. 数据生成
        print("\n[Step 1/5] 生成模拟数据...")
        generator = MarketingDataGenerator(seed=42)
        self.data = generator.run(n_users=n_users, n_days=n_days,
                                  conversion_rate=conversion_rate,
                                  output_dir='data')

        # 2. 归因模型
        print("\n[Step 2/5] 计算归因模型...")
        self.models = AttributionModels(self.data['touchpoints'])
        self.results['attribution_comparison'] = self.models.compare_models().to_dict()
        self.results['attribution_insights'] = self.models.get_channel_insights()
        print("  完成 6 种归因模型计算")

        # 3. 渠道分析
        print("\n[Step 3/6] 分析渠道效果...")
        self.analyzer = ChannelAnalyzer(self.data['touchpoints'], self.data['spend'])
        self.results['channel_metrics'] = self.analyzer.calculate_basic_metrics().to_dict('records')
        self.results['funnel_analysis'] = self.analyzer.analyze_funnel()
        self.results['budget_optimization'] = self.analyzer.optimize_budget()
        self.results['summary'] = self.analyzer.get_summary()
        print("  完成渠道 ROI 和漏斗分析")

        # 4. SQL 查询
        print("\n[Step 4/6] 执行 SQL 查询...")
        self.sql_runner = SQLRunner()
        self.sql_runner.create_tables(self.data['touchpoints'], self.data['spend'])
        sql_results = self.sql_runner.export_results(output_dir=os.path.join(self.output_dir, 'sql_results'))
        self.results['sql_results'] = {k: v.to_dict('records') for k, v in sql_results.items()}
        print(f"  完成 7 个 SQL 查询")

        # 5. 可视化
        print("\n[Step 5/6] 生成可视化图表...")
        self.visualizer = AttributionVisualizer(output_dir=os.path.join(self.output_dir, 'charts'))
        chart_paths = self.visualizer.generate_all_charts(
            self.models.run_all_models(),
            self.analyzer.calculate_basic_metrics(),
            self.analyzer.analyze_funnel(),
            self.data['touchpoints'],
            self.data['spend']
        )
        self.results['chart_paths'] = chart_paths
        print(f"  生成了 {len(chart_paths)} 张图表")

        # 6. 业务报告
        print("\n[Step 6/6] 生成业务报告...")
        report_path = self._generate_report()
        print(f"  报告已生成: {report_path}")

        # 保存结果
        self._save_results()

        print("\n" + "=" * 60)
        print("  分析完成！")
        print("=" * 60)

        return self.results

    def _generate_report(self) -> str:
        """生成 Markdown 业务报告"""
        summary = self.results['summary']
        metrics = self.results['channel_metrics']
        insights = self.results['attribution_insights']
        funnel = self.results['funnel_analysis']
        optimization = self.results['budget_optimization']

        md = []
        md.append("# 营销归因分析业务报告\n")
        md.append(f"> 生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")

        # 执行摘要
        md.append("## 一、执行摘要\n")
        md.append("### 核心发现\n")
        md.append(f"- **总花费**: ¥{summary['total_spend']:,.0f}\n")
        md.append(f"- **总收入**: ¥{summary['total_revenue']:,.0f}\n")
        md.append(f"- **整体 ROAS**: {summary['overall_roas']:.2f}x\n")
        md.append(f"- **整体 CPA**: ¥{summary['overall_cpa']:.2f}\n")
        md.append(f"- **最佳渠道**: {summary['best_channel']['name']} (ROAS: {summary['best_channel']['roas']:.2f}x)\n")
        md.append(f"- **待优化渠道**: {summary['worst_channel']['name']} (ROAS: {summary['worst_channel']['roas']:.2f}x)\n\n")

        # 归因分析
        md.append("## 二、归因模型对比\n")
        md.append("### 各模型最佳渠道\n")
        for model, channel in insights['best_by_model'].items():
            md.append(f"- **{model}**: {channel}\n")
        md.append("\n### 优化建议\n")
        for rec in insights['recommendations']:
            md.append(f"- {rec}\n")
        md.append("\n")

        # 渠道效果
        md.append("## 三、渠道效果分析\n")
        md.append("| 渠道 | 花费 | 收入 | ROAS | CPA | 转化率 |\n")
        md.append("|------|------|------|------|-----|--------|\n")
        for m in metrics:
            md.append(f"| {m['channel']} | ¥{m['spend']:,.0f} | ¥{m['revenue']:,.0f} | {m['roas']:.2f}x | ¥{m['cpa']:.2f} | {m['cvr']:.2%} |\n")
        md.append("\n")

        # 漏斗分析
        md.append("## 四、营销漏斗\n")
        md.append("| 阶段 | 数量 | 转化率 |\n")
        md.append("|------|------|--------|\n")
        fm = funnel
        md.append(f"| 曝光 | {fm['impressions']:,} | 100% |\n")
        md.append(f"| 点击 | {fm['clicks']:,} | {fm['ctr']:.2%} |\n")
        md.append(f"| 触达用户 | {fm['reach_users']:,} | {fm['clicks']/fm['impressions']:.2%} |\n")
        md.append(f"| 转化用户 | {fm['converted_users']:,} | {fm['overall_cv_rate']:.4%} |\n")
        md.append("\n")

        # 预算优化
        md.append("## 五、预算优化建议\n")
        for rec in optimization['recommendations']:
            if rec['type'] == 'increase':
                md.append(f"### 增加预算\n")
                md.append(f"渠道: {', '.join(rec['channels'])}\n")
                md.append(f"原因: {rec['reason']}\n\n")
            else:
                md.append(f"### 减少预算\n")
                md.append(f"渠道: {', '.join(rec['channels'])}\n")
                md.append(f"原因: {rec['reason']}\n\n")

        # 结论
        md.append("## 六、结论与建议\n")
        md.append("### 短期行动（1-2周）\n")
        md.append("1. **增加高 ROAS 渠道投入**: 将预算向表现优秀的渠道倾斜\n")
        md.append("2. **优化低效渠道创意**: 针对 CPA 较高的渠道优化广告素材\n")
        md.append("3. **建立归因追踪机制**: 确保所有渠道正确归因\n\n")

        md.append("### 中期优化（1-2月）\n")
        md.append("1. **测试不同归因窗口**: 根据业务特点选择最佳归因周期\n")
        md.append("2. **实施预算自动化**: 基于 ROAS 实时调整预算分配\n")
        md.append("3. **建立渠道健康度仪表盘**: 实时监控关键指标\n\n")

        md.append("### 长期战略（季度）\n")
        md.append("1. **引入数据驱动归因**: 使用 Markov Chain 或 Shapley Value\n")
        md.append("2. **建立营销组合模型**: 量化渠道间协同效应\n")
        md.append("3. **实施 Incrementality 测试**: 验证渠道真实增量贡献\n\n")

        report_path = os.path.join(self.output_dir, 'business_report.md')
        with open(report_path, 'w', encoding='utf-8') as f:
            f.writelines(md)

        return report_path

    def _save_results(self):
        """保存分析结果为 JSON"""
        # 转换不可序列化的对象
        results_copy = {}
        for key, value in self.results.items():
            if isinstance(value, pd.DataFrame):
                results_copy[key] = value.to_dict()
            elif isinstance(value, dict):
                results_copy[key] = value
            else:
                results_copy[key] = str(value)

        output_path = os.path.join(self.output_dir, 'analysis_results.json')
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(results_copy, f, ensure_ascii=False, indent=2, default=str)

        print(f"\n分析结果已保存: {output_path}")


def main():
    pipeline = AttributionPipeline(output_dir='reports')
    results = pipeline.run(
        n_users=10000,
        n_days=90,
        conversion_rate=0.15
    )

    print("\n图表文件:")
    for name, path in results['chart_paths'].items():
        print(f"  - {name}: {path}")


if __name__ == '__main__':
    main()
