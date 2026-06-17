"""SQL 查询模块：营销归因分析业务查询"""

import pandas as pd
import sqlite3
import os


class SQLRunner:
    """SQL 查询执行器"""

    def __init__(self, db_path: str = 'data/platform.db'):
        """初始化 SQL 执行器"""
        self.db_path = db_path
        os.makedirs(os.path.dirname(db_path), exist_ok=True)

    def _connect(self):
        """建立数据库连接"""
        return sqlite3.connect(self.db_path)

    def create_tables(self, touchpoints_df: pd.DataFrame, spend_df: pd.DataFrame):
        """创建数据表"""
        conn = self._connect()

        # 创建触点表
        touchpoints_df.to_sql('touchpoints', conn, if_exists='replace', index=False)

        # 创建投放表
        spend_df.to_sql('channel_spend', conn, if_exists='replace', index=False)

        conn.close()
        print("数据表已创建")

    def query_q1_channel_conversion_rate(self):
        """Q1: 各渠道转化率"""
        conn = self._connect()
        query = """
            SELECT 
                channel,
                COUNT(DISTINCT user_id) as total_users,
                SUM(CASE WHEN is_conversion = 1 THEN 1 ELSE 0 END) as conversions,
                ROUND(SUM(CASE WHEN is_conversion = 1 THEN 1 ELSE 0 END) * 100.0 / COUNT(DISTINCT user_id), 2) as conversion_rate
            FROM touchpoints
            GROUP BY channel
            ORDER BY conversion_rate DESC;
        """
        return pd.read_sql(query, conn)

    def query_q2_channel_spend_roi(self):
        """Q2: 各渠道花费与 ROI"""
        conn = self._connect()
        query = """
            SELECT 
                cs.channel,
                SUM(cs.spend) as total_spend,
                SUM(cs.revenue) as total_revenue,
                ROUND(SUM(cs.revenue) / NULLIF(SUM(cs.spend), 0), 2) as roas,
                ROUND(SUM(cs.conversions) * 1.0 / NULLIF(SUM(cs.clicks), 0) * 100, 2) as cvr
            FROM channel_spend cs
            GROUP BY cs.channel
            ORDER BY roas DESC;
        """
        return pd.read_sql(query, conn)

    def query_q3_touch_order_analysis(self):
        """Q3: 触点顺序对转化的影响"""
        conn = self._connect()
        query = """
            SELECT 
                touch_order,
                COUNT(*) as total_touches,
                SUM(CASE WHEN is_conversion = 1 THEN 1 ELSE 0 END) as conversions,
                ROUND(SUM(CASE WHEN is_conversion = 1 THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2) as conversion_rate
            FROM touchpoints
            GROUP BY touch_order
            ORDER BY touch_order;
        """
        return pd.read_sql(query, conn)

    def query_q4_daily_trend(self):
        """Q4: 每日投放趋势"""
        conn = self._connect()
        query = """
            SELECT 
                date,
                SUM(spend) as total_spend,
                SUM(clicks) as total_clicks,
                SUM(impressions) as total_impressions,
                SUM(conversions) as total_conversions,
                SUM(revenue) as total_revenue
            FROM channel_spend
            GROUP BY date
            ORDER BY date;
        """
        return pd.read_sql(query, conn)

    def query_q5_conversion_path_length(self):
        """Q5: 转化路径长度分布"""
        conn = self._connect()
        query = """
            SELECT 
                path_length,
                COUNT(DISTINCT user_id) as user_count,
                SUM(CASE WHEN is_conversion = 1 THEN 1 ELSE 0 END) as conversions,
                ROUND(SUM(CASE WHEN is_conversion = 1 THEN 1 ELSE 0 END) * 100.0 / COUNT(DISTINCT user_id), 2) as conversion_rate
            FROM touchpoints
            GROUP BY path_length
            ORDER BY path_length;
        """
        return pd.read_sql(query, conn)

    def query_q6_channel_interaction(self):
        """Q6: 渠道交互矩阵（前序→后序）"""
        conn = self._connect()
        query = """
            WITH user_paths AS (
                SELECT 
                    user_id,
                    channel,
                    touch_order,
                    LEAD(channel) OVER (PARTITION BY user_id ORDER BY touch_order) as next_channel
                FROM touchpoints
            )
            SELECT 
                channel as from_channel,
                next_channel as to_channel,
                COUNT(*) as transitions
            FROM user_paths
            WHERE next_channel IS NOT NULL
            GROUP BY channel, next_channel
            ORDER BY transitions DESC
            LIMIT 20;
        """
        return pd.read_sql(query, conn)

    def query_q7_high_value_users(self):
        """Q7: 高价值用户渠道分布"""
        conn = self._connect()
        query = """
            SELECT 
                channel,
                COUNT(DISTINCT user_id) as user_count,
                AVG(revenue) as avg_revenue,
                SUM(revenue) as total_revenue
            FROM touchpoints
            WHERE revenue > 100
            GROUP BY channel
            ORDER BY total_revenue DESC;
        """
        return pd.read_sql(query, conn)

    def run_all_queries(self) -> dict:
        """运行所有 SQL 查询"""
        queries = {
            'Q1_渠道转化率': self.query_q1_channel_conversion_rate(),
            'Q2_渠道ROI': self.query_q2_channel_spend_roi(),
            'Q3_触点顺序分析': self.query_q3_touch_order_analysis(),
            'Q4_每日趋势': self.query_q4_daily_trend(),
            'Q5_路径长度分布': self.query_q5_conversion_path_length(),
            'Q6_渠道交互矩阵': self.query_q6_channel_interaction(),
            'Q7_高价值用户渠道': self.query_q7_high_value_users(),
        }
        return queries

    def export_results(self, output_dir: str = 'data/sql_results'):
        """导出查询结果到 CSV"""
        os.makedirs(output_dir, exist_ok=True)
        queries = self.run_all_queries()

        for name, df in queries.items():
            filename = f"{name.replace(' ', '_')}.csv"
            df.to_csv(os.path.join(output_dir, filename), index=False, encoding='utf-8')

        print(f"SQL 查询结果已导出到 {output_dir}")
        return queries


if __name__ == '__main__':
    from attribution_analysis.data_generator import MarketingDataGenerator

    # 生成数据
    generator = MarketingDataGenerator(seed=42)
    data = generator.run(n_users=1000, n_days=30)

    # 执行 SQL 查询
    runner = SQLRunner()
    runner.create_tables(data['touchpoints'], data['spend'])
    results = runner.export_results()

    print("\nSQL 查询结果：")
    for name, df in results.items():
        print(f"\n{name}:")
        print(df)
