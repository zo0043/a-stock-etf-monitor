# A股 ETF 投资监控系统 v2.0

> 一站式 A股 ETF 投资分析工具：技术指标 × 策略回测 × 情绪分析 × 评分卡 × 可视化 × 推送通知

## ✨ 功能特性

### 📊 技术分析（9大指标）
- RSI、MACD、布林带、KDJ、ATR、OBV、WR、CCI、DMI
- 均线趋势（5/10/20/60日）
- 成交量异常检测
- 自动生成买卖信号和风险评分

### 📈 策略回测
- 基于 backtesting.py 的历史回测引擎
- 4种内置策略：RSI、MACD、布林带、组合策略
- 完整回测报告：胜率、夏普比率、最大回撤、年化收益
- 多策略对比分析

### 📰 新闻情绪分析
- 抓取东方财富/akshare 财经新闻
- 关键词+规则引擎情绪分析（无需 LLM API）
- 100+ 利好/利空关键词库
- 板块关联关键词匹配
- 情绪评分 (-100 ~ +100)

### 🎯 多维度评分卡
- 综合评分 = 技术面(40%) + 资金面(30%) + 情绪面(30%)
- A+ ~ D 评级体系
- 投资建议生成

### 📉 可视化图表
- K线图 + 技术指标叠加（mplfinance）
- 雷达图（多维度评分卡）
- 板块热力图
- 评分趋势图

### 💼 投资组合
- 基于评分的资产配置建议
- 板块分散化建议
- 板块轮动检测

### 🤖 Telegram Bot
- 命令交互：/scan, /analyze, /backtest, /portfolio
- 定时推送

### 📱 通知推送
- Bark 推送到 iPhone
- 风险预警 / 买入信号 / 每日报告

## 🚀 快速开始

```bash
# 安装依赖
pip install -r requirements.txt

# 扫描所有 ETF
python3 monitor.py scan

# 分析沪深300
python3 monitor.py analyze 510300

# RSI 策略回测
python3 monitor.py backtest 510300 rsi

# 新闻情绪分析
python3 monitor.py sentiment 半导体

# 多维度评分
python3 monitor.py score 510300

# 生成 K 线图
python3 monitor.py chart 510300 kline

# 投资组合建议
python3 monitor.py portfolio
```

## 📁 项目结构

```
a-stock-etf-monitor/
├── monitor.py              # 主入口 CLI
├── config.json             # 配置文件
├── requirements.txt        # 依赖
├── core/                   # 核心模块
│   ├── data.py             # 数据获取层
│   ├── indicators.py       # 技术指标（9大指标）
│   ├── analyzer.py         # 分析引擎
│   └── scorer.py           # 多维度评分
├── backtest/               # 回测模块
│   ├── engine.py           # 回测引擎
│   ├── strategies.py       # 策略库（4种）
│   └── report.py           # 回测报告
├── sentiment/              # 情绪分析
│   ├── crawler.py          # 新闻爬虫
│   ├── analyzer.py         # 情绪引擎
│   └── keywords.py         # 关键词库
├── visualization/          # 可视化
│   ├── charts.py           # 图表生成
│   └── templates.py        # 样式模板
├── bot/                    # Telegram Bot
│   ├── telegram_bot.py     # Bot 主程序
│   └── handlers.py         # 命令处理
├── notification/           # 通知推送
│   ├── bark.py             # Bark 推送
│   └── base.py             # 通知基类
├── tests/                  # 测试
│   ├── test_indicators.py
│   ├── test_backtest.py
│   ├── test_sentiment.py
│   ├── test_scorer.py
│   └── test_integration.py
└── output/                 # 图表输出
```

## ⚙️ 配置

编辑 `config.json`:

```json
{
  "bark_key": "your-bark-key",
  "risk_threshold": 60,
  "etf_list": {
    "510300.SS": {"name": "沪深300", "category": "宽基"}
  },
  "score_weights": {
    "technical": 0.4,
    "capital": 0.3,
    "sentiment": 0.3
  }
}
```

## 🧪 测试

```bash
cd ~/.openclaw/workspace/skills/a-stock-etf-monitor
python3 -m pytest tests/ -v
```

## 📜 License

MIT
