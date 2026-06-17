"""
数据生成模块：模拟用户营销路径数据

业务场景：电商平台用户从首次接触到最终转化的完整路径
- 渠道：搜索引擎广告、社交媒体广告、邮件营销、内容营销、联盟营销、直接访问
- 用户行为：曝光 → 点击 → 浏览 → 加购 → 结算 → 支付
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import os


class MarketingDataGenerator:
    """营销数据生成器"""

    # 渠道配置：转化率基准、每次点击成本、典型路径位置
    CHANNELS = {
        'Search Ads': {'cvr_base': 0.08, 'cpc': 2.5, 'position': 'late'},
        'Social Ads': {'cvr_base': 0.04, 'cpc': 1.8, 'position': 'early'},
        'Email': {'cvr_base': 0.06, 'cpc': 0.3, 'position': 'late'},
        'Content': {'cvr_base': 0.03, 'cpc': 0.0, 'position': 'middle'},
        'Affiliate': {'cvr_base': 0.07, 'cpc': 5.0, 'position': 'middle'},
        'Direct': {'cvr_base': 0.12, 'cpc': 0.0, 'position': 'late'},
        'Organic': {'cvr_base': 0.05, 'cpc': 0.0, 'position': 'early'},
    }

    # 渠道间转移概率（基于马尔可夫链思想）
    TRANSITION_PROBS = {
        ('Search Ads', 'Search Ads'): 0.3,
        ('Search Ads', 'Social Ads'): 0.15,
        ('Search Ads', 'Email'): 0.1,
        ('Search Ads', 'Content'): 0.1,
        ('Search Ads', 'Direct'): 0.2,
        ('Search Ads', 'Affiliate'): 0.05,
        ('Search Ads', 'Organic'): 0.1,
        ('Social Ads', 'Search Ads'): 0.2,
        ('Social Ads', 'Social Ads'): 0.25,
        ('Social Ads', 'Email'): 0.15,
        ('Social Ads', 'Content'): 0.15,
        ('Social Ads', 'Direct'): 0.15,
        ('Social Ads', 'Affiliate'): 0.05,
        ('Social Ads', 'Organic'): 0.05,
        ('Email', 'Search Ads'): 0.2,
        ('Email', 'Direct'): 0.35,
        ('Email', 'Email'): 0.3,
        ('Email', 'Content'): 0.1,
        ('Email', 'Affiliate'): 0.05,
        ('Content', 'Search Ads'): 0.2,
        ('Content', 'Direct'): 0.2,
        ('Content', 'Social Ads'): 0.15,
        ('Content', 'Content'): 0.2,
        ('Content', 'Affiliate'): 0.1,
        ('Content', 'Email'): 0.1,
        ('Content', 'Organic'): 0.05,
        ('Affiliate', 'Search Ads'): 0.2,
        ('Affiliate', 'Direct'): 0.3,
        ('Affiliate', 'Affiliate'): 0.2,
        ('Direct', 'Conversion'): 0.5,
        ('Direct', 'Direct'): 0.3,
        ('Direct', 'Search Ads'): 0.1,
        ('Direct', 'Email'): 0.1,
        ('Organic', 'Search Ads'): 0.15,
        ('Organic', 'Direct'): 0.25,
        ('Organic', 'Organic'): 0.3,
        ('Organic', 'Content'): 0.15,
        ('Organic', 'Social Ads'): 0.1,
        ('Organic', 'Email'): 0.05,
    }

    def __init__(self, seed=42):
        """初始化生成器"""
        self.rng = np.random.RandomState(seed)

    def generate_touchpoints(self, n_users=10000, n_days=90, conversion_rate=0.15):
        """
        生成用户触点数据

        参数:
            n_users: 用户数量
            n_days: 数据天数
            conversion_rate: 整体转化率

        返回:
            DataFrame: 用户触点数据
        """
        touchpoints = []
        start_date = datetime.now() - timedelta(days=n_days)

        for user_id in range(n_users):
            # 决定用户是否转化
            is_converted = self.rng.random() < conversion_rate

            # 生成首次触点渠道
            first_channels = ['Search Ads', 'Social Ads', 'Content', 'Organic', 'Affiliate']
            first_channel = self.rng.choice(first_channels, p=[0.3, 0.25, 0.2, 0.15, 0.1])

            # 决定路径长度（转化用户路径更长）
            if is_converted:
                path_length = self.rng.randint(3, 8)
            else:
                path_length = self.rng.randint(1, 5)

            # 生成路径
            channels = [first_channel]
            for _ in range(path_length - 1):
                current = channels[-1]
                # 选择下一个渠道
                next_channels = self._get_next_channel(current)
                if next_channels:
                    channels.append(self.rng.choice(next_channels))
                else:
                    break

            # 分配触达时间
            n_touchpoints = len(channels)
            days_offset = self.rng.uniform(0, n_days)
            base_time = start_date + timedelta(days=days_offset)

            # 生成每条触点记录
            for i, channel in enumerate(channels):
                touch_time = base_time + timedelta(hours=i * self.rng.randint(2, 48))
                if touch_time > datetime.now():
                    touch_time = datetime.now()

                # 根据渠道特性调整转化概率（排除 Conversion 特殊节点）
                if channel in self.CHANNELS:
                    channel_cvr = self.CHANNELS[channel]['cvr_base']
                    position = i / max(n_touchpoints - 1, 1)  # 0=早期, 1=晚期

                    # 晚期触点转化率更高
                    if self.CHANNELS[channel]['position'] == 'late':
                        position_bonus = position * 0.02
                    else:
                        position_bonus = (1 - position) * 0.01

                    # 是否转化（最后一条触点才可能转化）
                    if i == len(channels) - 1 and is_converted:
                        converted = True
                        revenue = self.rng.uniform(50, 500) * (1 + self.rng.random() * 2)
                    else:
                        converted = False
                        revenue = 0
                else:
                    # 未知渠道类型，跳过
                    continue

                touchpoints.append({
                    'user_id': f'user_{user_id}',
                    'touchpoint_id': f'tp_{user_id}_{i}',
                    'channel': channel,
                    'touch_time': touch_time,
                    'touch_order': i + 1,
                    'path_position': position,
                    'is_conversion': converted,
                    'revenue': revenue,
                    'is_converted_user': is_converted,
                    'path_length': n_touchpoints,
                })

        df = pd.DataFrame(touchpoints)
        return df.sort_values(['user_id', 'touch_order']).reset_index(drop=True)

    def _get_next_channel(self, current_channel):
        """根据当前渠道获取可能的下一个渠道"""
        next_channels = []
        for (from_ch, to_ch), prob in self.TRANSITION_PROBS.items():
            if from_ch == current_channel and prob > 0:
                next_channels.append((to_ch, prob))

        if not next_channels:
            return ['Direct']

        # 归一化概率
        total = sum(p for _, p in next_channels)
        channels, probs = zip(*[(ch, p/total) for ch, p in next_channels])
        return list(channels)

    def generate_channel_spend(self, df, n_days=90):
        """
        生成渠道每日投放数据

        参数:
            df: 触点数据
            n_days: 天数

        返回:
            DataFrame: 渠道每日投放数据
        """
        # 计算每条触点的成本
        df = df.copy()
        df['cost'] = df['channel'].apply(lambda x: self.CHANNELS[x]['cpc'])

        # 按天和渠道聚合
        df['date'] = pd.to_datetime(df['touch_time']).dt.date

        spend_data = []
        for (date, channel), group in df.groupby(['date', 'channel']):
            spend_data.append({
                'date': date,
                'channel': channel,
                'spend': group['cost'].sum() + self._get_base_spend(channel),
                'clicks': len(group),
                'impressions': int(len(group) * self.rng.uniform(10, 50)),
                'conversions': group['is_conversion'].sum(),
                'revenue': group['revenue'].sum(),
            })

        spend_df = pd.DataFrame(spend_data)

        # 填充每日基础投放（确保每天都有数据）
        all_dates = pd.date_range(end=datetime.now(), periods=n_days).date
        for channel in self.CHANNELS:
            for date in all_dates:
                if len(spend_df[(spend_df['date'] == date) & (spend_df['channel'] == channel)]) == 0:
                    spend_df = pd.concat([spend_df, pd.DataFrame([{
                        'date': date,
                        'channel': channel,
                        'spend': self._get_base_spend(channel),
                        'clicks': 0,
                        'impressions': 0,
                        'conversions': 0,
                        'revenue': 0,
                    }])], ignore_index=True)

        return spend_df.sort_values(['date', 'channel']).reset_index(drop=True)

    def _get_base_spend(self, channel):
        """获取渠道每日基础投放成本"""
        base_spend = {
            'Search Ads': 5000,
            'Social Ads': 3000,
            'Email': 500,
            'Content': 2000,
            'Affiliate': 2000,
            'Direct': 0,
            'Organic': 0,
        }
        return base_spend.get(channel, 1000)

    def generate_user_journeys(self, df):
        """
        生成用户路径数据（用于归因分析）

        参数:
            df: 触点数据

        返回:
            DataFrame: 用户路径数据
        """
        journeys = df.groupby('user_id').agg({
            'channel': lambda x: ' > '.join(x),
            'is_conversion': 'max',
            'revenue': 'max',
            'touch_time': ['min', 'max'],
            'touch_order': 'count',
        }).reset_index()

        journeys.columns = ['user_id', 'journey_path', 'converted', 'revenue', 'first_touch', 'last_touch', 'touch_count']
        journeys['first_channel'] = journeys['journey_path'].apply(lambda x: x.split(' > ')[0])
        journeys['last_channel'] = journeys['journey_path'].apply(lambda x: x.split(' > ')[-1])

        return journeys

    def run(self, n_users=10000, n_days=90, conversion_rate=0.15, output_dir='data'):
        """
        运行数据生成

        参数:
            n_users: 用户数量
            n_days: 数据天数
            conversion_rate: 整体转化率
            output_dir: 输出目录

        返回:
            dict: 包含所有生成数据的字典
        """
        print(f"开始生成数据: {n_users} 用户, {n_days} 天")

        # 生成触点数据
        print("  [1/3] 生成用户触点数据...")
        touchpoints_df = self.generate_touchpoints(n_users, n_days, conversion_rate)
        print(f"        生成了 {len(touchpoints_df)} 条触点记录")

        # 生成渠道投放数据
        print("  [2/3] 生成渠道投放数据...")
        spend_df = self.generate_channel_spend(touchpoints_df, n_days)
        print(f"        生成了 {len(spend_df)} 条投放记录")

        # 生成用户路径数据
        print("  [3/3] 生成用户路径数据...")
        journeys_df = self.generate_user_journeys(touchpoints_df)
        print(f"        生成了 {len(journeys_df)} 条路径记录")

        # 保存数据
        os.makedirs(output_dir, exist_ok=True)
        touchpoints_df.to_csv(os.path.join(output_dir, 'touchpoints.csv'), index=False)
        spend_df.to_csv(os.path.join(output_dir, 'channel_spend.csv'), index=False)
        journeys_df.to_csv(os.path.join(output_dir, 'user_journeys.csv'), index=False)

        print(f"\n数据已保存至 {output_dir}/")
        print(f"  - touchpoints.csv: {len(touchpoints_df)} 条")
        print(f"  - channel_spend.csv: {len(spend_df)} 条")
        print(f"  - user_journeys.csv: {len(journeys_df)} 条")

        return {
            'touchpoints': touchpoints_df,
            'spend': spend_df,
            'journeys': journeys_df,
        }


if __name__ == '__main__':
    generator = MarketingDataGenerator(seed=42)
    data = generator.run(n_users=10000, n_days=90, conversion_rate=0.15)
