#!/usr/bin/env python3
"""情绪分析模块测试"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import pytest

from sentiment.keywords import KeywordLibrary
from sentiment.analyzer import SentimentAnalyzer


# ==================== 关键词库测试 ====================

class TestKeywordLibrary:
    def test_positive_keywords(self):
        """利好关键词非空"""
        kw = KeywordLibrary()
        assert len(kw.get_positive_dict()) > 0

    def test_negative_keywords(self):
        """利空关键词非空"""
        kw = KeywordLibrary()
        assert len(kw.get_negative_dict()) > 0

    def test_custom_keywords(self):
        """自定义关键词"""
        kw = KeywordLibrary(
            custom_positive=[("测试利好", 8)],
            custom_negative=[("测试利空", 8)],
        )
        assert "测试利好" in kw.get_positive_dict()
        assert "测试利空" in kw.get_negative_dict()

    def test_sector_keywords(self):
        """板块关键词"""
        kw = KeywordLibrary()
        semi = kw.get_sector_keywords("半导体")
        assert "芯片" in semi
        assert len(semi) > 0

    def test_add_keyword(self):
        """动态添加关键词"""
        kw = KeywordLibrary()
        kw.add_positive("新利好", 7)
        assert "新利好" in kw.get_positive_dict()

    def test_unknown_sector(self):
        """未知板块返回空列表"""
        kw = KeywordLibrary()
        assert kw.get_sector_keywords("不存在的板块") == []


# ==================== 情绪分析测试 ====================

class TestSentimentAnalyzer:
    def test_analyze_positive_text(self):
        """利好文本分析"""
        sa = SentimentAnalyzer()
        result = sa.analyze_text("芯片板块大涨，半导体行业利好，业绩超预期")
        assert result["score"] > 0
        assert len(result["positive_hits"]) > 0

    def test_analyze_negative_text(self):
        """利空文本分析"""
        sa = SentimentAnalyzer()
        result = sa.analyze_text("市场暴跌，恐慌抛售，资金大幅流出")
        assert result["score"] < 0
        assert len(result["negative_hits"]) > 0

    def test_analyze_neutral_text(self):
        """中性文本分析"""
        sa = SentimentAnalyzer()
        result = sa.analyze_text("今天天气不错")
        assert result["score"] == 0
        assert len(result["positive_hits"]) == 0
        assert len(result["negative_hits"]) == 0

    def test_analyze_mixed_text(self):
        """混合情绪文本"""
        sa = SentimentAnalyzer()
        result = sa.analyze_text("虽然短期有利好，但存在较大风险，监管收紧")
        assert "positive_hits" in result
        assert "negative_hits" in result

    def test_analyze_news_list(self):
        """多条新闻分析"""
        sa = SentimentAnalyzer()
        news_list = [
            {"title": "政策支持利好出台", "content": "降准降息刺激经济"},
            {"title": "科技股暴跌", "content": "恐慌抛售大跌"},
        ]
        result = sa.analyze_news_list(news_list)
        assert result["count"] == 2
        assert "score" in result
        assert "positive_count" in result
        assert "negative_count" in result
        assert isinstance(result["score"], float)

    def test_empty_news_list(self):
        """空新闻列表"""
        sa = SentimentAnalyzer()
        result = sa.analyze_news_list([])
        assert result["score"] == 0
        assert result["count"] == 0

    def test_format_report(self):
        """报告格式化"""
        sa = SentimentAnalyzer()
        news = [
            {"title": "利好消息", "content": "政策支持大涨"},
        ]
        result = sa.analyze_news_list(news)
        result["etf_name"] = "测试"
        report = sa.format_report(result)
        assert "情绪分析" in report
        assert "测试" in report

    def test_generate_summary(self):
        """摘要生成"""
        result = {
            "score": 50,
            "count": 10,
            "positive_count": 7,
            "negative_count": 2,
            "neutral_count": 1,
            "top_positive": [("利好", 20)],
            "top_negative": [("风险", 5)],
        }
        summary = SentimentAnalyzer._generate_summary(result)
        assert "乐观" in summary
        assert "10条新闻" in summary
