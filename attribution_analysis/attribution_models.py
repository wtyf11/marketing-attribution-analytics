"""
多触点归因模型模块

实现了 6 种归因模型：
1. First Touch（首次触点归因）
2. Last Touch（末次触点归因）
3. Linear（线性归因）
4. Time Decay（时间衰减归因）
5. Position Based / U-Shaped（位置归因）
6. Markov Chain（马尔可夫链归因）

参考实现：
- House of Martech: Building Custom Attribution Models
- PPC Marketing Hub: Python Tools for Cross-Platform Attribution
"""

import pandas as pd
import numpy as np
import networkx as nx
from typing import Dict, List, Tuple
from collections import defaultdict


class AttributionModels:
    """多触点归因模型计算器"""

    def __init__(self, touchpoints_df: pd.DataFrame):
        """
        初始化归因模型

        参数:
            touchpoints_df: 用户触点数据
        """
        self.df = touchpoints_df
        self.channels = touchpoints_df['channel'].unique()
        self.conversions = touchpoints_df[touchpoints_df['is_conversion'] == True]

    def first_touch_attribution(self) -> pd.Series:
        """
        首次触点归因：将 100% 功劳归于首次触点渠道

        适用场景：品牌推广效果评估
        """
        # 获取转化用户的首次触点
        converted_users = self.conversions['user_id'].unique()
        first_touches = self.df[
            (self.df['user_id'].isin(converted_users)) &
            (self.df['touch_order'] == 1)
        ]['channel'].value_counts()

        # 归一化为百分比
        attribution = first_touches / first_touches.sum()
        return attribution

    def last_touch_attribution(self) -> pd.Series:
        """
        末次触点归因：将 100% 功劳归于最后一次触点渠道

        适用场景：效果广告效果评估
        """
        # 获取转化用户的最后一次触点
        converted_users = self.conversions['user_id'].unique()
        last_touches = self.df[
            (self.df['user_id'].isin(converted_users)) &
            (self.df['touch_order'] == self.df['path_length'])
        ]['channel'].value_counts()

        # 归一化为百分比
        attribution = last_touches / last_touches.sum()
        return attribution

    def linear_attribution(self) -> pd.Series:
        """
        线性归因：平均分配功劳给路径中所有触点

        适用场景：通用场景，公平对待所有渠道
        """
        # 获取转化用户的触点
        converted_users = self.conversions['user_id'].unique()
        converted_touches = self.df[self.df['user_id'].isin(converted_users)]

        # 每条路径平均分配
        attribution = converted_touches.groupby('channel').size()
        attribution = attribution / attribution.sum()
        return attribution

    def time_decay_attribution(self, half_life_days: float = 7) -> pd.Series:
        """
        时间衰减归因：越接近转化的触点获得越多功劳

        参数:
            half_life_days: 半衰期（天）

        适用场景：需要考虑用户决策周期的场景
        """
        converted_users = self.conversions['user_id'].unique()
        converted_touches = self.df[self.df['user_id'].isin(converted_users)].copy()

        # 计算每条路径的时间衰减权重
        def calc_decay_weights(group):
            group = group.sort_values('touch_order')
            n_touches = len(group)
            # 权重从第一次到最后一次递增（指数衰减的反向）
            weights = np.array([2 ** (i / max(n_touches - 1, 1)) for i in range(n_touches)])
            return weights / weights.sum()

        # 为每条路径计算权重
        weights_dict = {}
        for user_id, group in converted_touches.groupby('user_id'):
            weights = calc_decay_weights(group)
            for idx, weight in zip(group.index, weights):
                weights_dict[idx] = weight

        converted_touches['decay_weight'] = converted_touches.index.map(weights_dict)

        # 按渠道聚合
        attribution = converted_touches.groupby('channel')['decay_weight'].sum()
        attribution = attribution / attribution.sum()
        return attribution

    def position_based_attribution(self, first_weight: float = 0.4, last_weight: float = 0.4) -> pd.Series:
        """
        位置归因（U型归因）：首次和末次各获得一定比例，中间平均分配剩余部分

        参数:
            first_weight: 首次触点权重
            last_weight: 末次触点权重

        适用场景：需要平衡拉新和转化效果的场景

        U型归因逻辑：
        - 首次触点：40%
        - 末次触点：40%
        - 中间触点：20%（平均分配）
        """
        converted_users = self.conversions['user_id'].unique()
        converted_touches = self.df[self.df['user_id'].isin(converted_users)].copy()

        middle_weight = 1 - first_weight - last_weight

        def calc_position_weights(group):
            group = group.sort_values('touch_order')
            n_touches = len(group)
            weights = []

            for i in range(n_touches):
                if n_touches == 1:
                    # 只有一个触点时，平均分配首尾权重
                    weights.append((first_weight + last_weight) / 2)
                elif i == 0:
                    weights.append(first_weight)
                elif i == n_touches - 1:
                    weights.append(last_weight)
                else:
                    # 中间触点平均分配 middle_weight
                    weights.append(middle_weight / (n_touches - 2))

            return np.array(weights)

        # 为每条路径计算权重
        weights_dict = {}
        for user_id, group in converted_touches.groupby('user_id'):
            weights = calc_position_weights(group)
            for idx, weight in zip(group.index, weights):
                weights_dict[idx] = weight

        converted_touches['position_weight'] = converted_touches.index.map(weights_dict)

        # 按渠道聚合
        attribution = converted_touches.groupby('channel')['position_weight'].sum()
        attribution = attribution / attribution.sum()
        return attribution

    def markov_chain_attribution(self) -> pd.Series:
        """
        马尔可夫链归因：基于移除效应计算每个渠道的真实贡献

        核心思想：如果移除某个渠道后整体转化概率下降更多，说明该渠道贡献更大

        适用场景：数据驱动的归因，需要量化渠道间相互影响

        参考：Markov Chain Attribution Model (House of Martech)
        """
        # 构建用户路径图
        converted_users = self.conversions['user_id'].unique()
        converted_touches = self.df[self.df['user_id'].isin(converted_users)].copy()

        # 添加开始和结束节点
        def build_user_path(group):
            group = group.sort_values('touch_order')
            channels = group['channel'].tolist()
            return ['Start'] + channels + ['Conversion']

        # 构建转移矩阵
        transition_counts = defaultdict(int)
        for user_id, group in converted_touches.groupby('user_id'):
            path = build_user_path(group)
            for i in range(len(path) - 1):
                transition_counts[(path[i], path[i + 1])] += 1

        # 计算转移概率
        transition_probs = {}
        from_states = defaultdict(int)
        for (from_ch, to_ch), count in transition_counts.items():
            from_states[from_ch] += count

        for (from_ch, to_ch), count in transition_counts.items():
            transition_probs[(from_ch, to_ch)] = count / from_states[from_ch]

        # 计算整体转化概率
        G = nx.DiGraph()
        for (from_ch, to_ch), prob in transition_probs.items():
            G.add_edge(from_ch, to_ch, weight=prob)

        def calc_conversion_probability(graph, exclude_channel=None):
            """计算从 Start 到 Conversion 的概率"""
            if exclude_channel:
                # 移除该渠道的所有边
                edges_to_remove = [(u, v) for u, v, d in graph.edges(data=True)
                                   if exclude_channel in [u, v]]
                temp_graph = graph.copy()
                temp_graph.remove_edges_from(edges_to_remove)
                g = temp_graph
            else:
                g = graph

            # 检查是否有路径到达 Conversion
            if not nx.has_path(g, 'Start', 'Conversion'):
                return 0

            # 使用图论方法计算概率
            try:
                # 简单近似：使用最长路径概率
                paths = list(nx.all_simple_paths(g, 'Start', 'Conversion'))
                max_prob = 0
                for path in paths:
                    prob = 1
                    for i in range(len(path) - 1):
                        prob *= g[path[i]][path[i + 1]]['weight']
                    max_prob = max(max_prob, prob)
                return max_prob
            except:
                return 0

        # 计算移除效应
        baseline_prob = calc_conversion_probability(G)
        removal_effects = {}

        for channel in self.channels:
            prob_without = calc_conversion_probability(G, exclude_channel=channel)
            effect = (baseline_prob - prob_without) / baseline_prob if baseline_prob > 0 else 0
            removal_effects[channel] = effect

        # 归一化为归因分数
        total_effect = sum(removal_effects.values())
        if total_effect > 0:
            attribution = pd.Series(removal_effects) / total_effect
        else:
            attribution = pd.Series({ch: 1/len(self.channels) for ch in self.channels})

        return attribution

    def run_all_models(self) -> Dict[str, pd.Series]:
        """
        运行所有归因模型

        返回:
            dict: 各模型归因结果
        """
        results = {
            'First Touch': self.first_touch_attribution(),
            'Last Touch': self.last_touch_attribution(),
            'Linear': self.linear_attribution(),
            'Time Decay': self.time_decay_attribution(),
            'Position Based': self.position_based_attribution(),
            'Markov Chain': self.markov_chain_attribution(),
        }

        return results

    def compare_models(self) -> pd.DataFrame:
        """
        比较所有归因模型的结果

        返回:
            DataFrame: 归因结果对比表
        """
        results = self.run_all_models()

        # 转换为 DataFrame
        comparison_df = pd.DataFrame(results)

        # 计算各渠道的平均归因
        comparison_df['Average'] = comparison_df.mean(axis=1)

        # 按平均归因排序
        comparison_df = comparison_df.sort_values('Average', ascending=False)

        return comparison_df.round(4)

    def get_channel_insights(self) -> Dict:
        """
        获取渠道洞察

        返回:
            dict: 渠道分析洞察
        """
        results = self.run_all_models()
        comparison_df = pd.DataFrame(results)

        # 找出各模型中表现最好的渠道
        best_by_model = comparison_df.idxmax().to_dict()

        # 找出变化最大的渠道（标准差）
        comparison_df['Std'] = comparison_df.drop('Average', errors='ignore').std(axis=1)
        most_variable = comparison_df['Std'].idxmax()

        # 计算首次 vs 末次归因的差异
        first_vs_last = {
            channel: results['First Touch'].get(channel, 0) - results['Last Touch'].get(channel, 0)
            for channel in self.channels
        }

        insights = {
            'best_by_model': best_by_model,
            'most_variable_channel': most_variable,
            'first_vs_last_diff': first_vs_last,
            'recommendations': self._generate_recommendations(results),
        }

        return insights

    def _generate_recommendations(self, results: Dict) -> List[str]:
        """生成优化建议"""
        recommendations = []

        # 首次触点归因高 vs 末次触点归因高
        first_touch = results['First Touch']
        last_touch = results['Last Touch']

        for channel in self.channels:
            first_val = first_touch.get(channel, 0)
            last_val = last_touch.get(channel, 0)

            if first_val > 0.25 and last_val < 0.15:
                recommendations.append(
                    f"【{channel}】首次触点归因高({first_val:.1%})但末次触点低({last_val:.1%})："
                    f"建议加强该渠道的再营销投放，提高转化收口能力"
                )
            elif last_val > 0.25 and first_val < 0.15:
                recommendations.append(
                    f"【{channel}】末次触点归因高({last_val:.1%})但首次触点低({first_val:.1%})："
                    f"建议增加该渠道的品牌曝光，扩大首次触达"
                )

        # 马尔可夫链归因
        markov = results['Markov Chain']
        if markov.max() > 0.3:
            best_channel = markov.idxmax()
            recommendations.append(
                f"【{best_channel}】马尔可夫链归因最高({markov.max():.1%})："
                f"该渠道是转化路径的关键节点，应重点投入"
            )

        return recommendations


if __name__ == '__main__':
    # 测试归因模型
    from .data_generator import MarketingDataGenerator

    generator = MarketingDataGenerator(seed=42)
    data = generator.run(n_users=1000, n_days=30)

    models = AttributionModels(data['touchpoints'])
    results = models.compare_models()
    print("\n归因模型对比结果：")
    print(results)
