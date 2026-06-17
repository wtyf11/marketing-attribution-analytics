# 营销归因分析 · 数据分析项目

> 基于多触点归因模型的渠道效果分析与 ROI 优化建议
> 覆盖 6 种归因模型 / 渠道 ROI 分析 / 预算优化 / 交互看板

---

## 一、项目概述

### 业务场景
模拟 **电商平台** 营销渠道分析的真实场景：
- **7 大营销渠道**：搜索引擎广告、社交媒体广告、邮件营销、内容营销、联盟营销、直接访问、自然流量
- **完整用户路径**：曝光 → 点击 → 浏览 → 加购 → 结算 → 支付
- **多触点归因**：用户从首次触达到最终转化，可能经历多个渠道

### 核心问题
1. **哪些渠道对转化贡献最大？**（归因模型选择）
2. **各渠道的 ROI 是否合理？**（预算分配优化）
3. **如何调整预算能提升整体效果？**（优化建议）

---

## 二、技术亮点

| 亮点 | 说明 |
|------|------|
| **6 种归因模型** | 首次/末次/线性/时间衰减/U型/Markov Chain |
| **马尔可夫链归因** | 基于移除效应的数据驱动归因 |
| **ROI 完整分析** | ROAS、CPA、CTR、CVR 全覆盖 |
| **预算优化算法** | 基于 ROAS 阈值的自动化预算建议 |
| **交互式看板** | Streamlit 6 Tab 完整分析 |
| **SQL 查询** | 7 个业务查询，覆盖渠道效果、用户路径、转化分析 |

---

## 三、项目结构

```
marketing-attribution-analytics/
├── pyproject.toml           # 包管理配置
├── requirements.txt         # 依赖
├── README.md               # 本文件
│
├── attribution_analysis/    # 核心分析模块
│   ├── __init__.py
│   ├── data_generator.py    # 数据生成（用户路径模拟）
│   ├── attribution_models.py # 6 种归因模型
│   ├── channel_analysis.py  # 渠道 ROI 分析
│   ├── visualization.py     # 可视化（桑基图/热力图）
│   ├── sql_runner.py        # SQL 查询执行器
│   └── run_pipeline.py      # 主流程脚本
│
├── sql/                    # SQL 查询文件
│   └── queries.sql         # 7 个业务查询
│
├── dashboard/               # 看板层
│   └── app.py              # Streamlit 交互看板
│
├── reports/                 # 输出层
│   ├── charts/             # 可视化图表
│   ├── business_report.md   # 业务报告
│   └── analysis_results.json # 分析结果
│
├── data/                   # 数据层（生成后）
│   ├── touchpoints.csv     # 用户触点数据
│   ├── channel_spend.csv   # 渠道投放数据
│   └── user_journeys.csv   # 用户路径数据
│
└── tests/                  # 单元测试
    └── test_*.py
```

---

## 四、技术栈

| 类别 | 工具 | 用途 |
|------|------|------|
| 数据处理 | Pandas, NumPy | 数据清洗、聚合、分析 |
| 图网络 | NetworkX | Markov Chain 转移矩阵 |
| 可视化 | Plotly, Matplotlib | 交互图、静态图 |
| 看板 | Streamlit | 6 Tab 交互看板 |
| 测试 | pytest | 单元测试 |
| CI/CD | GitHub Actions | 自动测试 |

---

## 五、运行方式

### 5.1 一键运行全流程
```bash
cd marketing-attribution-analytics
python -m attribution_analysis.run_pipeline
```

### 5.2 启动 Streamlit 看板
```bash
streamlit run dashboard/app.py
```

### 5.3 单独运行分析模块
```bash
# 数据生成
python -m attribution_analysis.data_generator

# 归因模型
python -m attribution_analysis.attribution_models

# 渠道分析
python -m attribution_analysis.channel_analysis
```

---

## 六、归因模型详解

### 6.1 First Touch（首次触点归因）
- **逻辑**：100% 功劳归于用户首次触达的渠道
- **适用**：品牌推广效果评估
- **优点**：简单直观，识别拉新渠道
- **缺点**：忽视转化收口渠道

### 6.2 Last Touch（末次触点归因）
- **逻辑**：100% 功劳归于用户最后一次触达的渠道
- **适用**：效果广告效果评估
- **优点**：识别转化收口渠道
- **缺点**：忽视种草/认知渠道

### 6.3 Linear（线性归因）
- **逻辑**：平均分配功劳给路径中所有触点
- **适用**：通用场景
- **优点**：公平对待所有渠道
- **缺点**：忽视渠道位置差异

### 6.4 Time Decay（时间衰减归因）
- **逻辑**：越接近转化的触点获得越多功劳
- **适用**：需要考虑用户决策周期
- **优点**：考虑转化时机
- **缺点**：低估早期种草渠道

### 6.5 Position Based / U-Shaped（U型归因）
- **逻辑**：首次和末次各 40%，中间平均分配 20%
- **适用**：平衡拉新和转化
- **优点**：平衡首尾渠道
- **缺点**：权重固定，不够灵活

### 6.6 Markov Chain（马尔可夫链归因）
- **逻辑**：基于移除效应计算渠道真实贡献
- **适用**：数据驱动归因
- **优点**：量化渠道间相互影响
- **缺点**：计算复杂度高

---

## 七、核心指标说明

| 指标 | 公式 | 说明 |
|------|------|------|
| CTR | 点击数 / 曝光数 | 点击率 |
| CVR | 转化数 / 点击数 | 转化率 |
| CPA | 花费 / 转化数 | 获客成本 |
| ROAS | 收入 / 花费 | 广告支出回报率 |
| ROI | (收入×毛利率-花费) / 花费 | 投资回报率 |

---

## 八、面试常考 Q&A

**Q1：为什么需要多种归因模型？**
A：不同业务场景适合不同模型。首次触点适合品牌推广，末次触点适合效果广告，U型适合平衡场景，Markov 适合数据驱动决策。

**Q2：Markov Chain 归因的原理是什么？**
A：通过构建用户路径转移矩阵，计算移除某渠道后整体转化概率的下降幅度，作为该渠道的移除效应，最后归一化为归因分数。

**Q3：ROAS 和 ROI 的区别？**
A：ROAS = 收入/花费，衡量广告本身的效率；ROI = (收入×毛利率-花费)/花费，衡量整体投资回报，考虑了成本。

**Q4：如何判断渠道是否值得投入？**
A：一般 ROAS > 1 为盈亏平衡，ROAS > 3 为优秀。但需结合业务特点和战略目标综合判断。

---

## 九、后续扩展方向

1. **Shapley Value 归因**：基于博弈论的公平归因方法
2. **营销组合模型 (MMM)**：量化渠道间协同效应
3. **Incrementality 测试**：验证渠道真实增量贡献
4. **实时归因看板**：对接真实投放数据

---

## 十、参考资源

- [House of Martech - Markov Chain Attribution](https://houseofmartech.com/blog/building-custom-attribution-models-with-sql-and-python)
- [PPC Marketing Hub - Python Attribution Tools](https://www.ppcmarketinghub.com/blog/python-tools-cross-platform-attribution-modeling/)
- [PyAttrScore - Attribution Package](https://pypi.org/project/pyattrscore/)
