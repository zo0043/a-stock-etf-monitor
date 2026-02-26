#!/usr/bin/env python3
"""
情绪分析引擎
基于关键词 + 规则的新闻情绪分析（不依赖外部 LLM）
"""

import logging
from datetime import datetime
from typing import Dict, List, Optional, Tuple

from .keywords import KeywordLibrary
from .crawler import NewsCrawler

logger = logging.getLogger(__name__)


class SentimentAnalyzer:
    """新闻情绪分析引擎"""

    def __init__(self, config: Optional[dict] = None):
        self.config = config or {}
        kw_cfg = self.config.get("sentiment", {})
        custom_pos = [(k, v) for k, v in kw_cfg.get("custom_positive", {}).items()]
        custom_neg = [(k, v) for k, v in kw_cfg.get("custom_negative", {}).items()]
        self.keywords = KeywordLibrary(
            custom_positive=custom_pos or None,
            custom_negative=custom_neg or None,
        )
        self.crawler = NewsCrawler(config)

    def analyze_text(self, text: str) -> Dict:
        """分析单条文本的情绪

        Args:
            text: 新闻标题 + 正文

        Returns:
            {score: float, positive_hits: [...], negative_hits: [...]}
        """
        pos_dict = self.keywords.get_positive_dict()
        neg_dict = self.keywords.get_negative_dict()

        pos_hits: List[Tuple[str, int]] = []
        neg_hits: List[Tuple[str, int]] = []

        for kw, weight in pos_dict.items():
            count = text.count(kw)
            if count > 0:
                pos_hits.append((kw, weight * count))

        for kw, weight in neg_dict.items():
            count = text.count(kw)
            if count > 0:
                neg_hits.append((kw, weight * count))

        pos_total = sum(w for _, w in pos_hits)
        neg_total = sum(w for _, w in neg_hits)

        # 计算分数 (-100 ~ +100)
        total = pos_total + neg_total
        if total == 0:
            score = 0.0
        else:
            score = ((pos_total - neg_total) / total) * 100

        return {
            "score": round(score, 1),
            "positive_total": pos_total,
            "negative_total": neg_total,
            "positive_hits": sorted(pos_hits, key=lambda x: -x[1])[:5],
            "negative_hits": sorted(neg_hits, key=lambda x: -x[1])[:5],
        }

    def analyze_news_list(self, news_list: List[Dict]) -> Dict:
        """分析多条新闻的综合情绪

        Args:
            news_list: 新闻列表

        Returns:
            综合情绪结果
        """
        if not news_list:
            return {
                "score": 0.0,
                "count": 0,
                "positive_count": 0,
                "negative_count": 0,
                "neutral_count": 0,
                "details": [],
                "top_positive": [],
                "top_negative": [],
            }

        details = []
        scores = []
        all_pos_kw: Dict[str, int] = {}
        all_neg_kw: Dict[str, int] = {}

        for news in news_list:
            text = f"{news.get('title', '')} {news.get('content', '')}"
            result = self.analyze_text(text)
            result["title"] = news.get("title", "")
            result["time"] = news.get("time", "")
            details.append(result)
            scores.append(result["score"])

            for kw, w in result["positive_hits"]:
                all_pos_kw[kw] = all_pos_kw.get(kw, 0) + w
            for kw, w in result["negative_hits"]:
                all_neg_kw[kw] = all_neg_kw.get(kw, 0) + w

        avg_score = sum(scores) / len(scores)
        positive_count = sum(1 for s in scores if s > 10)
        negative_count = sum(1 for s in scores if s < -10)
        neutral_count = len(scores) - positive_count - negative_count

        top_pos = sorted(all_pos_kw.items(), key=lambda x: -x[1])[:5]
        top_neg = sorted(all_neg_kw.items(), key=lambda x: -x[1])[:5]

        return {
            "score": round(avg_score, 1),
            "count": len(news_list),
            "positive_count": positive_count,
            "negative_count": negative_count,
            "neutral_count": neutral_count,
            "details": details,
            "top_positive": top_pos,
            "top_negative": top_neg,
        }

    def analyze_etf(
        self,
        etf_name: str,
        sector_keywords: List[str] = None,
        news_count: int = 20,
    ) -> Dict:
        """分析 ETF 相关新闻情绪

        Args:
            etf_name: ETF 名称（如 '半导体'）
            sector_keywords: 板块关联关键词
            news_count: 抓取新闻条数

        Returns:
            {score, news_count, details, summary, ...}
        """
        if sector_keywords is None:
            sector_keywords = self.keywords.get_sector_keywords(etf_name)

        # 抓取新闻
        news = self.crawler.fetch_etf_news(etf_name, sector_keywords, count=news_count)

        # 分析
        result = self.analyze_news_list(news)
        result["etf_name"] = etf_name
        result["query_keywords"] = [etf_name] + (sector_keywords or [])

        # 生成摘要
        result["summary"] = self._generate_summary(result)

        return result

    @staticmethod
    def _generate_summary(result: Dict) -> str:
        """生成情绪分析摘要"""
        score = result["score"]
        total = result["count"]
        pos = result["positive_count"]
        neg = result["negative_count"]

        if total == 0:
            return "暂无相关新闻"

        if score > 50:
            tone = "非常乐观"
        elif score > 20:
            tone = "偏乐观"
        elif score > -20:
            tone = "中性"
        elif score > -50:
            tone = "偏悲观"
        else:
            tone = "非常悲观"

        summary = f"情绪{tone}({score:+.0f}分)，共{total}条新闻，利好{pos}条/利空{neg}条"

        top_pos = result.get("top_positive", [])
        top_neg = result.get("top_negative", [])
        if top_pos:
            summary += f"。热点关键词: {', '.join([k for k, _ in top_pos[:3]])}"
        if top_neg:
            summary += f"。风险关键词: {', '.join([k for k, _ in top_neg[:3]])}"

        return summary

    def format_report(self, result: Dict) -> str:
        """格式化情绪分析报告"""
        lines = []
        etf_name = result.get("etf_name", "")
        lines.append(f"📰 新闻情绪分析 - {etf_name}")
        lines.append("=" * 50)

        score = result["score"]
        if score > 20:
            icon = "🟢"
        elif score > -20:
            icon = "🟡"
        else:
            icon = "🔴"

        lines.append(f"\n{icon} 情绪评分: {score:+.1f} / 100")
        lines.append(f"📊 新闻统计: 利好{result['positive_count']}条 | "
                      f"中性{result['neutral_count']}条 | "
                      f"利空{result['negative_count']}条 (共{result['count']}条)")

        # 摘要
        lines.append(f"\n📝 {result.get('summary', '')}")

        # 热点关键词
        top_pos = result.get("top_positive", [])
        top_neg = result.get("top_negative", [])
        if top_pos:
            lines.append(f"\n✨ 利好关键词:")
            for kw, w in top_pos[:5]:
                lines.append(f"   • {kw} (权重:{w})")
        if top_neg:
            lines.append(f"\n⚠️ 利空关键词:")
            for kw, w in top_neg[:5]:
                lines.append(f"   • {kw} (权重:{w})")

        # 新闻详情
        details = result.get("details", [])
        if details:
            lines.append(f"\n📰 相关新闻:")
            for d in details[:10]:
                s = d["score"]
                icon = "🟢" if s > 10 else ("🔴" if s < -10 else "⚪")
                lines.append(f"   {icon} [{s:+.0f}] {d['title']}")

        lines.append("\n" + "=" * 50)
        return "\n".join(lines)
