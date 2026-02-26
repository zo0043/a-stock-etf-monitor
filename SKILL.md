---
name: a-stock-etf-monitor
description: A股 ETF 投资机会监控系统 v2.0。技术分析(RSI/MACD/KDJ/布林带等10+指标)、历史回测、新闻情绪分析、多维度评分卡、可视化图表、Telegram Bot、Bark推送。
allowed-tools: Bash(a-stock-etf:*)
---

# A股 ETF 投资监控系统 v2.0

## 快速开始

```bash
# 扫描所有 ETF（技术分析 + 买卖信号）
python3 ~/.openclaw/workspace/skills/a-stock-etf-monitor/monitor.py scan

# 板块分析（行业轮动 + 资金流向）
python3 ~/.openclaw/workspace/skills/a-stock-etf-monitor/monitor.py sectors

# 完整市场报告
python3 ~/.openclaw/workspace/skills/a-stock-etf-monitor/monitor.py report

# 预警模式（定时任务，只在有信号时推送）
python3 ~/.openclaw/workspace/skills/a-stock-etf-monitor/monitor.py alert

# 重点关注列表
python3 ~/.openclaw/workspace/skills/a-stock-etf-monitor/monitor.py watch
```

## 新增功能 (v2.0)

### 回测系统

```bash
# RSI 策略回测
python3 ~/.openclaw/workspace/skills/a-stock-etf-monitor/monitor.py backtest 510300 --strategy rsi

# MACD 策略回测
python3 ~/.openclaw/workspace/skills/a-stock-etf-monitor/monitor.py backtest 510300 --strategy macd

# 布林带策略回测
python3 ~/.openclaw/workspace/skills/a-stock-etf-monitor/monitor.py backtest 512480 --strategy boll

# 组合策略回测
python3 ~/.openclaw/workspace/skills/a-stock-etf-monitor/monitor.py backtest 510300 --strategy combo
```

支持策略：`rsi` / `macd` / `boll` / `combo`（组合策略）
回测报告含：胜率、最大回撤、夏普比率、年化收益率

### 新闻情绪分析

```bash
# 分析某板块的新闻情绪
python3 ~/.openclaw/workspace/skills/a-stock-etf-monitor/monitor.py sentiment 半导体
```

- 抓取东方财富/新浪财经新闻
- 100+ 利好/利空关键词库
- 情绪评分 -100 ~ +100
- 板块关联关键词匹配

### 多维度评分

```bash
# ETF 综合评分
python3 ~/.openclaw/workspace/skills/a-stock-etf-monitor/monitor.py score 510300
```

三维度加权：技术面(40%) + 资金面(30%) + 情绪面(30%)

### 可视化图表

```bash
# 生成 K线 + 指标图表
python3 ~/.openclaw/workspace/skills/a-stock-etf-monitor/monitor.py chart 510300
```

图表类型：K线图、雷达图（评分卡）、板块热力图、趋势图
保存到 `output/` 目录

### 投资组合

```bash
# 生成投资组合建议
python3 ~/.openclaw/workspace/skills/a-stock-etf-monitor/monitor.py portfolio
```

### Telegram Bot

```bash
# 启动 Bot（需设置 TELEGRAM_BOT_TOKEN）
python3 ~/.openclaw/workspace/skills/a-stock-etf-monitor/monitor.py bot
```

命令：`/scan` `/report` `/analyze <代码>` `/backtest <代码>` `/portfolio` `/subscribe`

## 命令总览

| 命令 | 说明 | 版本 |
|------|------|------|
| `scan` | 扫描所有 ETF 技术信号 | v1.0 |
| `sectors` | 板块分析 | v1.0 |
| `report` | 完整市场报告 | v1.0 |
| `alert` | 预警模式（定时任务） | v1.0 |
| `analyze <代码>` | 分析单个 ETF | v1.0 |
| `watch` | 重点关注列表 | v1.0 |
| `backtest <代码>` | 历史回测 | v2.0 |
| `sentiment <板块>` | 新闻情绪分析 | v2.0 |
| `score <代码>` | 多维度评分 | v2.0 |
| `chart <代码>` | 生成图表 | v2.0 |
| `portfolio` | 投资组合建议 | v2.0 |
| `bot` | 启动 Telegram Bot | v2.0 |

## 参数选项

```bash
--no-push          # 不推送通知
--json             # JSON 输出
--threshold N      # 风险阈值（默认 60）
--strategy NAME    # 回测策略 (rsi/macd/boll/combo)
--period PERIOD    # 数据周期 (3mo/6mo/1y/2y)
```

## 技术指标 (10+)

RSI、MACD、布林带、KDJ、ATR、OBV、WR、CCI、DMI (ADX/+DI/-DI)、均线系统(MA5/10/20/60)

## 配置文件

`config.json`:

```json
{
  "bark_key": "your-bark-key",
  "risk_threshold": 60,
  "score_weights": {
    "technical": 0.4,
    "capital": 0.3,
    "sentiment": 0.3
  }
}
```

## 模块架构

```
core/        → 数据获取 + 指标计算 + 分析引擎 + 评分系统
backtest/    → 回测引擎 + 策略库 + 报告生成
sentiment/   → 新闻爬虫 + 情绪分析 + 关键词库
visualization/ → K线图 + 雷达图 + 热力图
bot/         → Telegram Bot + 命令处理
notification/ → Bark 推送
tests/       → pytest 测试套件
```
