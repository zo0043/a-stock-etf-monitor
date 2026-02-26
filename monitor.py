#!/usr/bin/env python3
"""
A股 ETF 投资监控系统 v2.0
主入口 - CLI 命令行工具

支持命令:
    scan        扫描所有 ETF
    sectors     板块分析
    report      完整报告
    alert       预警模式（定时任务）
    analyze     分析单个 ETF
    watch       查看关注列表
    backtest    回测策略
    sentiment   新闻情绪分析
    score       多维度评分
    chart       生成图表
    portfolio   投资组合建议
    bot         启动 Telegram Bot
"""

import argparse
import json
import logging
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

# 确保项目根目录在 path 中
SKILL_DIR = Path(__file__).parent
sys.path.insert(0, str(SKILL_DIR))

# ==================== 配置 ====================

CONFIG_FILE = SKILL_DIR / "config.json"
STATE_FILE = SKILL_DIR / "state.json"

DEFAULT_CONFIG = {
    "bark_key": os.environ.get("BARK_KEY", "WpDF7ajYM9x7xmUzWupW4L"),
    "bark_group": "A股ETF",
    "risk_threshold": 60,
    "opportunity_threshold": 40,
    "notify_on_opportunity": True,
    "notify_on_risk": True,
    "etf_list": {
        "510300.SS": {"name": "沪深300", "category": "宽基"},
        "510050.SS": {"name": "上证50", "category": "宽基"},
        "159915.SZ": {"name": "创业板", "category": "宽基"},
        "510500.SS": {"name": "中证500", "category": "宽基"},
        "588000.SS": {"name": "科创50", "category": "宽基"},
        "512880.SS": {"name": "证券", "category": "行业"},
        "512660.SS": {"name": "军工", "category": "行业"},
        "515790.SS": {"name": "光伏", "category": "行业"},
        "512480.SS": {"name": "半导体", "category": "行业"},
        "159825.SZ": {"name": "农业", "category": "行业"},
        "512010.SS": {"name": "医药", "category": "行业"},
        "512800.SS": {"name": "银行", "category": "行业"},
        "518880.SS": {"name": "黄金", "category": "商品"},
    },
}


def load_config() -> dict:
    """加载配置"""
    config = DEFAULT_CONFIG.copy()
    if CONFIG_FILE.exists():
        try:
            with open(CONFIG_FILE) as f:
                user_config = json.load(f)
                config.update(user_config)
        except Exception:
            pass
    return config


def setup_logging(verbose: bool = False) -> None:
    """配置日志"""
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%H:%M:%S",
    )


# ==================== 命令实现 ====================

def cmd_scan(config: dict, push: bool = True, json_output: bool = False) -> List[Dict]:
    """扫描所有 ETF"""
    from core.analyzer import ETFAnalyzer
    from notification.bark import BarkNotifier

    now = datetime.now()
    print(f"\n{'='*55}")
    print(f"📊 A股 ETF 扫描 ({now.strftime('%Y-%m-%d %H:%M')})")
    print(f"{'='*55}")

    analyzer = ETFAnalyzer(config)
    results = analyzer.scan_all()

    high_risk = []
    buy_opps = []

    for r in results:
        if r["risk"] >= config.get("risk_threshold", 60):
            high_risk.append(r)
        if r.get("opportunities"):
            buy_opps.append(r)

        icon = "🔴" if r['risk'] >= 60 else "🟡" if r['risk'] >= 30 else "🟢"
        code = r["ticker"].split('.')[0]
        print(f"\n{icon} {r['name']} ({code})")
        print(f"   ¥{r['price']} ({r['daily_chg']:+.2f}%) | RSI:{r.get('rsi', 0):.0f} | 风险:{r['risk']}/100")

        if r.get('alerts'):
            print(f"   ⚠️ {', '.join(r['alerts'])}")
        if r.get('opportunities'):
            print(f"   ✨ {', '.join(r['opportunities'])}")

    print(f"\n{'='*55}")
    print(f"📋 汇总: 买入机会 {len(buy_opps)} | 高风险 {len(high_risk)} | 总计 {len(results)}")
    print(f"{'='*55}\n")

    if json_output:
        safe = [{k: v for k, v in r.items() if k not in ("history", "_series")} for r in results]
        print(json.dumps(safe, ensure_ascii=False, indent=2, default=str))

    if push:
        notifier = BarkNotifier(config)
        if high_risk and config.get("notify_on_risk"):
            title = f"🔴 ETF风险预警 ({len(high_risk)})"
            body = "\n".join([f"{r['name']}: 风险{r['risk']} - {', '.join(r['alerts'][:2])}" for r in high_risk[:5]])
            if notifier.send(title, body):
                print("📱 已推送风险预警")

        golden = [r for r in buy_opps if "MACD金叉" in r.get("opportunities", [])]
        if golden and not high_risk and config.get("notify_on_opportunity"):
            title = f"✨ ETF买入机会 ({len(golden)})"
            body = "\n".join([f"{r['name']}: ¥{r['price']} - {', '.join(r['opportunities'][:2])}" for r in golden[:5]])
            if notifier.send(title, body):
                print("📱 已推送买入机会")

    return results


def cmd_sectors(config: dict, push: bool = True) -> Dict:
    """板块分析"""
    from core.data import DataFetcher

    now = datetime.now()
    print(f"\n{'='*55}")
    print(f"📊 A股板块分析 ({now.strftime('%Y-%m-%d %H:%M')})")
    print(f"{'='*55}")

    fetcher = DataFetcher(config)
    data = fetcher.get_sector_data()

    if data["indices"]:
        print("\n📈 市场指数")
        print("-" * 40)
        for name, info in data["indices"].items():
            chg = info["change_pct"]
            color = "🔴" if chg > 0 else "🟢"
            print(f"  {color} {name}: {info['price']:.2f} ({chg:+.2f}%)")

    industries = data["industries"]
    if not industries.empty:
        print("\n🏭 行业板块")
        print("-" * 40)
        print("  领涨:")
        for _, row in industries.head(5).iterrows():
            print(f"    🔴 {row['name']}: +{row['change_pct']:.2f}%")
        print("  领跌:")
        for _, row in industries.tail(5).iloc[::-1].iterrows():
            print(f"    🟢 {row['name']}: {row['change_pct']:.2f}%")

    concepts = data["concepts"]
    if not concepts.empty:
        print("\n💡 热门概念 Top 5")
        print("-" * 40)
        for _, row in concepts.head(5).iterrows():
            chg = row['change_pct']
            print(f"  {row['name']}: {chg:+.2f}%")

    print(f"\n{'='*55}\n")

    if push:
        from notification.bark import BarkNotifier
        notifier = BarkNotifier(config)
        idx_str = " | ".join([f"{k}:{v['change_pct']:+.1f}%" for k, v in data["indices"].items()])
        if not industries.empty:
            top_up = industries.head(3)['name'].tolist()
            notifier.send(f"📊 板块 {now.strftime('%H:%M')}", f"{idx_str}\n领涨: {', '.join(top_up)}")

    return data


def cmd_report(config: dict, push: bool = True):
    """完整报告"""
    print("\n" + "=" * 60)
    print("📊 A股市场完整报告")
    print("=" * 60)
    cmd_sectors(config, push=False)
    results = cmd_scan(config, push=False)

    if push:
        from notification.bark import BarkNotifier
        notifier = BarkNotifier(config)
        high_risk = [r for r in results if r["risk"] >= 60]
        opportunities = [r for r in results if r.get("opportunities")]
        title = f"📊 A股日报 {datetime.now().strftime('%m/%d %H:%M')}"
        parts = []
        if high_risk:
            parts.append(f"⚠️ 高风险: {', '.join([r['name'] for r in high_risk[:3]])}")
        if opportunities:
            parts.append(f"✨ 机会: {', '.join([r['name'] for r in opportunities[:3]])}")
        if not parts:
            parts.append("市场平稳，无特别信号")
        notifier.send(title, "\n".join(parts))


def cmd_alert(config: dict):
    """预警模式"""
    from core.analyzer import ETFAnalyzer
    from notification.bark import BarkNotifier

    analyzer = ETFAnalyzer(config)
    notifier = BarkNotifier(config)
    results = analyzer.scan_all()

    now = datetime.now()
    high_risk = [r for r in results if r["risk"] >= config.get("risk_threshold", 60)]
    golden = [r for r in results if "MACD金叉" in r.get("opportunities", [])]

    if high_risk:
        print(f"[{now.strftime('%H:%M')}] 🔴 高风险: {[r['name'] for r in high_risk]}")
        if config.get("notify_on_risk"):
            title = "🔴 ETF风险预警"
            body = "\n".join([f"{r['name']}: {r['risk']}分 - {', '.join(r['alerts'][:2])}" for r in high_risk[:5]])
            notifier.send(title, body)

    if golden and not high_risk:
        print(f"[{now.strftime('%H:%M')}] ✨ 金叉: {[r['name'] for r in golden]}")
        if config.get("notify_on_opportunity"):
            title = "✨ ETF买入信号"
            body = "\n".join([f"{r['name']}: ¥{r['price']} - MACD金叉" for r in golden[:5]])
            notifier.send(title, body)

    if not high_risk and not golden:
        print(f"[{now.strftime('%H:%M')}] ✅ 市场正常")


def cmd_analyze(ticker: str, config: dict):
    """分析单个 ETF"""
    from core.data import DataFetcher
    from core.analyzer import ETFAnalyzer

    if '.' not in ticker:
        ticker = DataFetcher.code_to_ticker(ticker)

    etf_list = config.get("etf_list", {})
    name = etf_list.get(ticker, {}).get("name", ticker)

    analyzer = ETFAnalyzer(config)
    r = analyzer.analyze(ticker, name, period="6mo")

    if not r:
        print(f"❌ 无法获取 {ticker} 数据")
        return

    print(f"\n{'='*50}")
    print(f"📊 {r['name']} ({ticker}) 详细分析")
    print(f"{'='*50}")
    print(f"\n💰 价格: ¥{r['price']}")
    print(f"   日涨跌: {r['daily_chg']:+.2f}%")
    print(f"\n📈 技术指标:")
    print(f"   RSI(14): {r.get('rsi', 'N/A')}")
    print(f"   MACD: {r.get('macd_cross') or '无信号'}")
    print(f"   布林带: {r.get('boll_position', 'N/A')}")
    print(f"   均线趋势: {r.get('ma_trend', 'N/A')}")
    print(f"   KDJ: K={r.get('k', 'N/A')} D={r.get('d', 'N/A')} J={r.get('j', 'N/A')}")
    print(f"   ATR: {r.get('atr', 'N/A')}")
    print(f"   CCI: {r.get('cci', 'N/A')}")
    print(f"   WR: {r.get('wr', 'N/A')}")
    print(f"   成交量比: {r.get('vol_ratio', 'N/A')}x")

    icon = "🔴" if r['risk'] >= 60 else "🟡" if r['risk'] >= 30 else "🟢"
    print(f"\n{icon} 风险评分: {r['risk']}/100")

    if r.get('alerts'):
        print(f"\n⚠️ 风险提示:")
        for a in r['alerts']:
            print(f"   • {a}")
    if r.get('opportunities'):
        print(f"\n✨ 买入机会:")
        for o in r['opportunities']:
            print(f"   • {o}")
    print(f"\n{'='*50}\n")


def cmd_watch(config: dict, push: bool = True):
    """查看关注列表"""
    from core.analyzer import ETFAnalyzer
    from notification.bark import BarkNotifier

    watchlist = config.get("watchlist", {})
    if not watchlist:
        print("📋 关注列表为空")
        return

    now = datetime.now()
    print(f"\n{'='*55}")
    print(f"👀 重点关注列表 ({now.strftime('%Y-%m-%d %H:%M')})")
    print(f"{'='*55}")

    analyzer = ETFAnalyzer(config)
    results = []
    for ticker, info in watchlist.items():
        r = analyzer.analyze(ticker, info.get("name", ""))
        if r:
            r["watch_reason"] = info.get("reason", "")
            results.append(r)
            icon = "🔴" if r['risk'] >= 60 else "🟡" if r['risk'] >= 30 else "🟢"
            code = ticker.split('.')[0]
            print(f"\n{icon} {r['name']} ({code})")
            print(f"   ¥{r['price']} ({r['daily_chg']:+.2f}%) | RSI:{r.get('rsi', 0):.0f} | 风险:{r['risk']}/100")
            print(f"   📝 {r['watch_reason']}")
            if r.get('alerts'):
                print(f"   ⚠️ {', '.join(r['alerts'])}")
            if r.get('opportunities'):
                print(f"   ✨ {', '.join(r['opportunities'])}")

    print(f"\n{'='*55}")
    print(f"📋 共关注 {len(results)} 只 ETF")
    print(f"{'='*55}\n")

    if push:
        notifier = BarkNotifier(config)
        signals = [r for r in results if r.get('opportunities') or r.get('alerts')]
        if signals:
            title = f"👀 关注ETF ({now.strftime('%H:%M')})"
            lines = []
            for r in signals[:5]:
                status = r['opportunities'][0] if r.get('opportunities') else r['alerts'][0]
                lines.append(f"{r['name']}: {r['daily_chg']:+.1f}% - {status}")
            notifier.send(title, "\n".join(lines))


def cmd_backtest(ticker: str, config: dict, strategy: str = "rsi",
                 start: str = None, end: str = None):
    """回测"""
    from core.data import DataFetcher
    from backtest.engine import BacktestEngine
    from backtest.report import BacktestReport

    if '.' not in ticker:
        ticker = DataFetcher.code_to_ticker(ticker)

    etf_list = config.get("etf_list", {})
    name = etf_list.get(ticker, {}).get("name", ticker)

    fetcher = DataFetcher(config)
    if start and end:
        hist = fetcher.get_etf_history_by_date(ticker, start, end)
    else:
        hist = fetcher.get_etf_history(ticker, period="1y")

    if hist is None or len(hist) < 50:
        print(f"❌ {ticker} 数据不足，无法回测（需要 >=50 条）")
        return

    engine = BacktestEngine(config)

    if strategy == "all":
        results = engine.run_all_strategies(hist)
        report = BacktestReport.format_comparison(results, name)
        print(report)
    else:
        result = engine.run(hist, strategy=strategy)
        report = BacktestReport.format_summary(result["summary"], strategy, name)
        print(report)


def cmd_sentiment(etf_name: str, config: dict):
    """新闻情绪分析"""
    from sentiment.analyzer import SentimentAnalyzer

    sa = SentimentAnalyzer(config)
    result = sa.analyze_etf(etf_name)
    report = sa.format_report(result)
    print(report)


def cmd_score(ticker: str, config: dict):
    """多维度评分"""
    from core.data import DataFetcher
    from core.analyzer import ETFAnalyzer
    from core.scorer import MultiDimensionScorer
    from sentiment.analyzer import SentimentAnalyzer

    if '.' not in ticker:
        ticker = DataFetcher.code_to_ticker(ticker)

    etf_list = config.get("etf_list", {})
    name = etf_list.get(ticker, {}).get("name", ticker)

    analyzer = ETFAnalyzer(config)
    r = analyzer.analyze(ticker, name)
    if not r:
        print(f"❌ 无法获取 {ticker} 数据")
        return

    # 情绪分析
    sa = SentimentAnalyzer(config)
    sent = sa.analyze_etf(name, news_count=10)

    scorer = MultiDimensionScorer(config)
    score = scorer.score(r, sentiment_score=sent.get("score", 0))

    print(f"\n{'='*50}")
    print(f"📊 {name} ({ticker}) 多维度评分")
    print(f"{'='*50}")
    print(f"\n🏆 综合评分: {score['total']:.1f}/100 ({score['grade']})")
    print(f"💡 {score['suggestion']}")

    tech = score['technical']
    cap = score['capital']
    sent_score = score['sentiment']
    print(f"\n📈 技术面: {tech['total']:.1f}/100 (权重{score['weights']['technical']*100:.0f}%)")
    for k, v in tech['details'].items():
        label = {"rsi": "RSI", "macd": "MACD", "ma_trend": "均线", "boll": "布林带", "kdj": "KDJ"}.get(k, k)
        print(f"   {label}: {v:.1f}/20")

    print(f"\n💰 资金面: {cap['total']:.1f}/100 (权重{score['weights']['capital']*100:.0f}%)")
    for k, v in cap['details'].items():
        label = {"volume": "成交量", "fund_flow": "资金流向"}.get(k, k)
        print(f"   {label}: {v:.1f}/50")

    print(f"\n📰 情绪面: {sent_score['total']:.1f}/100 (权重{score['weights']['sentiment']*100:.0f}%)")
    print(f"   新闻情绪原始分: {sent_score.get('raw_score', 0):+.1f}")

    print(f"\n{'='*50}\n")


def cmd_chart(ticker: str, config: dict, chart_type: str = "kline"):
    """生成图表"""
    from core.data import DataFetcher
    from core.analyzer import ETFAnalyzer
    from visualization.charts import ChartGenerator

    if '.' not in ticker:
        ticker = DataFetcher.code_to_ticker(ticker)

    etf_list = config.get("etf_list", {})
    name = etf_list.get(ticker, {}).get("name", ticker)

    analyzer = ETFAnalyzer(config)
    r = analyzer.analyze(ticker, name, period="6mo")
    if not r:
        print(f"❌ 无法获取 {ticker} 数据")
        return

    gen = ChartGenerator(config)

    if chart_type == "kline":
        path = gen.candlestick(r["history"], title=f"{name} K线图", indicators=r.get("_series"))
        if path:
            print(f"✅ K线图已保存: {path}")
    elif chart_type == "radar":
        from core.scorer import MultiDimensionScorer
        scorer = MultiDimensionScorer(config)
        score = scorer.score(r)
        path = gen.radar_chart(score, title=f"{name} 评分雷达图")
        if path:
            print(f"✅ 雷达图已保存: {path}")
    elif chart_type == "heatmap":
        results = analyzer.scan_all()
        path = gen.heatmap(results)
        if path:
            print(f"✅ 热力图已保存: {path}")
    else:
        print(f"未知图表类型: {chart_type}，可选: kline, radar, heatmap")


def cmd_portfolio(config: dict):
    """投资组合建议"""
    from core.analyzer import ETFAnalyzer
    from core.scorer import MultiDimensionScorer

    analyzer = ETFAnalyzer(config)
    scorer = MultiDimensionScorer(config)
    results = analyzer.scan_all()

    scored = []
    for r in results:
        s = scorer.score(r)
        scored.append({
            "name": r["name"],
            "ticker": r["ticker"],
            "category": r.get("category", ""),
            "price": r["price"],
            "daily_chg": r["daily_chg"],
            "score": s,
        })

    scored.sort(key=lambda x: -x["score"]["total"])

    print(f"\n{'='*60}")
    print(f"📊 投资组合建议 ({datetime.now().strftime('%Y-%m-%d %H:%M')})")
    print(f"{'='*60}")

    print(f"\n🏆 综合评分排名:")
    print(f"{'排名':<4} {'名称':<10} {'评分':<6} {'等级':<4} {'日涨跌':<8} {'建议'}")
    print("-" * 60)
    for i, item in enumerate(scored, 1):
        s = item["score"]
        print(f"{i:<4} {item['name']:<10} {s['total']:<6.1f} {s['grade']:<4} "
              f"{item['daily_chg']:+.2f}%{'':>4} {s['suggestion']}")

    print(f"\n💼 建议配置:")
    top = [s for s in scored if s["score"]["total"] >= 60]
    mid = [s for s in scored if 40 <= s["score"]["total"] < 60]
    low = [s for s in scored if s["score"]["total"] < 40]

    if top:
        weight = min(60, len(top) * 15)
        print(f"  🟢 重仓 ({weight}%): {', '.join([s['name'] for s in top[:4]])}")
    if mid:
        weight = min(30, len(mid) * 10)
        print(f"  🟡 轻仓 ({weight}%): {', '.join([s['name'] for s in mid[:4]])}")
    if low:
        print(f"  🔴 回避: {', '.join([s['name'] for s in low[:4]])}")

    cats = {}
    for s in scored[:5]:
        cat = s["category"]
        if cat not in cats:
            cats[cat] = []
        cats[cat].append(s["name"])

    print(f"\n📊 板块分布:")
    for cat, names in cats.items():
        print(f"  {cat}: {', '.join(names)}")

    print(f"\n{'='*60}\n")


def cmd_bot(config: dict):
    """启动 Telegram Bot"""
    from bot.telegram_bot import ETFTelegramBot
    bot = ETFTelegramBot(config)
    bot.run()


# ==================== 主程序 ====================

def main():
    parser = argparse.ArgumentParser(
        description="A股 ETF 投资监控系统 v2.0",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  %(prog)s scan                    # 扫描所有 ETF
  %(prog)s analyze 510300          # 分析沪深300
  %(prog)s backtest 510300 rsi     # RSI 策略回测
  %(prog)s backtest 510300 all     # 所有策略对比
  %(prog)s sentiment 半导体         # 半导体情绪分析
  %(prog)s score 510300            # 多维度评分
  %(prog)s chart 510300 kline      # 生成K线图
  %(prog)s portfolio               # 投资组合建议
  %(prog)s bot                     # 启动 Telegram Bot
"""
    )

    parser.add_argument(
        "command",
        nargs="?",
        default="scan",
        choices=[
            "scan", "sectors", "report", "alert", "analyze", "watch",
            "backtest", "sentiment", "score", "chart", "portfolio", "bot",
        ],
        help="命令",
    )
    parser.add_argument("args", nargs="*", help="命令参数")
    parser.add_argument("--no-push", action="store_true", help="不推送通知")
    parser.add_argument("--json", action="store_true", help="JSON 输出")
    parser.add_argument("--threshold", type=int, default=60, help="风险阈值")
    parser.add_argument("--start", type=str, help="回测起始日期 YYYY-MM-DD")
    parser.add_argument("--end", type=str, help="回测结束日期 YYYY-MM-DD")
    parser.add_argument("-v", "--verbose", action="store_true", help="详细日志")

    args = parser.parse_args()

    setup_logging(args.verbose)
    config = load_config()
    config["risk_threshold"] = args.threshold

    cmd = args.command
    cmd_args = args.args

    if cmd == "scan":
        cmd_scan(config, push=not args.no_push, json_output=args.json)
    elif cmd == "sectors":
        cmd_sectors(config, push=not args.no_push)
    elif cmd == "report":
        cmd_report(config, push=not args.no_push)
    elif cmd == "alert":
        cmd_alert(config)
    elif cmd == "watch":
        cmd_watch(config, push=not args.no_push)
    elif cmd == "analyze":
        if not cmd_args:
            print("用法: monitor.py analyze <ETF代码>")
            return
        cmd_analyze(cmd_args[0], config)
    elif cmd == "backtest":
        if not cmd_args:
            print("用法: monitor.py backtest <ETF代码> [策略]")
            print("策略: rsi, macd, bollinger, combo, all")
            return
        ticker = cmd_args[0]
        strategy = cmd_args[1] if len(cmd_args) > 1 else "rsi"
        cmd_backtest(ticker, config, strategy, args.start, args.end)
    elif cmd == "sentiment":
        if not cmd_args:
            print("用法: monitor.py sentiment <ETF名称/关键词>")
            return
        cmd_sentiment(cmd_args[0], config)
    elif cmd == "score":
        if not cmd_args:
            print("用法: monitor.py score <ETF代码>")
            return
        cmd_score(cmd_args[0], config)
    elif cmd == "chart":
        if not cmd_args:
            print("用法: monitor.py chart <ETF代码> [kline|radar|heatmap]")
            return
        ticker = cmd_args[0]
        chart_type = cmd_args[1] if len(cmd_args) > 1 else "kline"
        cmd_chart(ticker, config, chart_type)
    elif cmd == "portfolio":
        cmd_portfolio(config)
    elif cmd == "bot":
        cmd_bot(config)


if __name__ == "__main__":
    main()
