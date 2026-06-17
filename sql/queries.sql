-- 营销归因分析 SQL 查询

-- Q1: 各渠道转化率
SELECT 
    channel,
    COUNT(DISTINCT user_id) as total_users,
    SUM(CASE WHEN is_conversion = 1 THEN 1 ELSE 0 END) as conversions,
    ROUND(SUM(CASE WHEN is_conversion = 1 THEN 1 ELSE 0 END) * 100.0 / COUNT(DISTINCT user_id), 2) as conversion_rate
FROM touchpoints
GROUP BY channel
ORDER BY conversion_rate DESC;

-- Q2: 各渠道花费与 ROI
SELECT 
    cs.channel,
    SUM(cs.spend) as total_spend,
    SUM(cs.revenue) as total_revenue,
    ROUND(SUM(cs.revenue) / NULLIF(SUM(cs.spend), 0), 2) as roas,
    ROUND(SUM(cs.conversions) * 1.0 / NULLIF(SUM(cs.clicks), 0) * 100, 2) as cvr
FROM channel_spend cs
GROUP BY cs.channel
ORDER BY roas DESC;

-- Q3: 触点顺序对转化的影响
SELECT 
    touch_order,
    COUNT(*) as total_touches,
    SUM(CASE WHEN is_conversion = 1 THEN 1 ELSE 0 END) as conversions,
    ROUND(SUM(CASE WHEN is_conversion = 1 THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2) as conversion_rate
FROM touchpoints
GROUP BY touch_order
ORDER BY touch_order;

-- Q4: 每日投放趋势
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

-- Q5: 转化路径长度分布
SELECT 
    path_length,
    COUNT(DISTINCT user_id) as user_count,
    SUM(CASE WHEN is_conversion = 1 THEN 1 ELSE 0 END) as conversions,
    ROUND(SUM(CASE WHEN is_conversion = 1 THEN 1 ELSE 0 END) * 100.0 / COUNT(DISTINCT user_id), 2) as conversion_rate
FROM touchpoints
GROUP BY path_length
ORDER BY path_length;

-- Q6: 渠道交互矩阵（前序→后序）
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

-- Q7: 高价值用户渠道分布
SELECT 
    channel,
    COUNT(DISTINCT user_id) as user_count,
    AVG(revenue) as avg_revenue,
    SUM(revenue) as total_revenue
FROM touchpoints
WHERE revenue > 100
GROUP BY channel
ORDER BY total_revenue DESC;