#!/usr/bin/env python3
"""
Telegram Bot 命令处理器
"""

import logging
from typing import Dict, Optional

logger = logging.getLogger(__name__)


class CommandHandlers:
    """Telegram Bot 命令处理逻辑"""

    def __init__(self, config: dict):
        self.config = config

    def handle_scan(self) -> Dict:
        """处理 /scan 命令"""
        from core.analyzer import ETFAnalyzer

        analyzer = ETFAnalyzer(self.config)
        results = analyzer.scan_all()

        text_parts = ["📊 *ETF 扫描结果*\n"]
        high_risk = []
        opportunities = []

        for r in results:
            if r["risk"] >= 60:
                icon = "🔴"
                high_risk.append(r)
            elif r["risk"] >= 30:
                icon = "🟡"
            else:
                icon = "🟢"
                if r.get("opportunities"):
                    opportunities.append(r)

            code = r["ticker"].split(".")[0]
            text_parts.append(
                f"{icon} *{r['name']}*({code}) ¥{r['price']} "
                f"({r['daily_chg']:+.2f}%) 风险:{r['risk']}"
            )
            if r.get("alerts"):
                text_parts.append(f"  ⚠️ {', '.join(r['alerts'][:2])}")
            if r.get("opportunities"):
                text_parts.append(f"  ✨ {', '.join(r['opportunities'][:2])}")

        text_parts.append(f"\n📋 机会 {len(opportunities)} | 高风险 {len(high_risk)} | 共 {len(results)}")

        return {
            "text": "\n".join(text_parts),
            "results": results,
            "parse_mode": "Markdown",
        }

    def handle_analyze(self, code: str) -> Dict:
        """处理 /analyze <code> 命令"""
        from core.data import DataFetcher
        from core.analyzer import ETFAnalyzer

        ticker = DataFetcher.code_to_ticker(code)
        etf_list = self.config.get("etf_list", {})
        name = etf_list.get(ticker, {}).get("name", code)

        analyzer = ETFAnalyzer(self.config)
        r = analyzer.analyze(ticker, name)

        if not r:
            return {"text": f"❌ 无法获取 {code} 数据", "parse_mode": "Markdown"}

        text = (
            f"📊 *{r['name']}* ({code})\n\n"
            f"💰 价格: ¥{r['price']} ({r['daily_chg']:+.2f}%)\n"
            f"📈 RSI: {r.get('rsi', 'N/A')}\n"
            f"📈 MACD: {r.get('macd_cross') or '无信号'}\n"
            f"📈 布林带: {r.get('boll_position', 'N/A')}\n"
            f"📈 均线: {r.get('ma_trend', 'N/A')}\n"
            f"📊 量比: {r.get('vol_ratio', 'N/A')}x\n"
            f"{'🔴' if r['risk'] >= 60 else '🟡' if r['risk'] >= 30 else '🟢'} "
            f"风险: {r['risk']}/100\n"
        )

        if r.get("alerts"):
            text += f"\n⚠️ *风险*: {', '.join(r['alerts'])}"
        if r.get("opportunities"):
            text += f"\n✨ *机会*: {', '.join(r['opportunities'])}"

        return {"text": text, "result": r, "parse_mode": "Markdown"}

    def handle_backtest(self, code: str, strategy: str = "rsi") -> Dict:
        """处理 /backtest <code> 命令"""
        from core.data import DataFetcher
        from backtest.engine import BacktestEngine
        from backtest.report import BacktestReport

        fetcher = DataFetcher(self.config)
        ticker = DataFetcher.code_to_ticker(code)
        etf_list = self.config.get("etf_list", {})
        name = etf_list.get(ticker, {}).get("name", code)

        hist = fetcher.get_etf_history(ticker, period="1y")
        if hist is None or len(hist) < 50:
            return {"text": f"❌ {code} 数据不足，无法回测"}

        engine = BacktestEngine(self.config)
        result = engine.run(hist, strategy=strategy)
        report = BacktestReport.format_summary(result["summary"], strategy, name)

        return {"text": f"```\n{report}\n```", "result": result, "parse_mode": "Markdown"}

    def handle_portfolio(self) -> Dict:
        """处理 /portfolio 命令"""
        from core.analyzer import ETFAnalyzer
        from core.scorer import MultiDimensionScorer

        analyzer = ETFAnalyzer(self.config)
        scorer = MultiDimensionScorer(self.config)
        results = analyzer.scan_all()

        scored = []
        for r in results:
            s = scorer.score(r)
            scored.append({"name": r["name"], "ticker": r["ticker"], "score": s})

        scored.sort(key=lambda x: -x["score"]["total"])

        text_parts = ["📊 *投资组合建议*\n"]
        for i, item in enumerate(scored[:5], 1):
            s = item["score"]
            text_parts.append(
                f"{i}. *{item['name']}* - 评分 {s['total']:.0f} "
                f"({s['grade']}) {s['suggestion']}"
            )

        text_parts.append(f"\n💡 以上排名基于技术面+资金面+情绪面综合评分")

        return {"text": "\n".join(text_parts), "scored": scored, "parse_mode": "Markdown"}

    def handle_report(self) -> Dict:
        """处理 /report 命令"""
        scan = self.handle_scan()
        return scan
