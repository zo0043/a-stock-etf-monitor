#!/usr/bin/env python3
"""评分系统测试"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import pytest

from core.scorer import MultiDimensionScorer


# ==================== 评分系统测试 ====================

class TestMultiDimensionScorer:
    @pytest.fixture
    def scorer(self):
        return MultiDimensionScorer({})

    @pytest.fixture
    def bullish_analysis(self):
        """看多分析数据"""
        return {
            "rsi": 25,
            "dif": 0.5,
            "dea": 0.3,
            "macd_cross": "金叉",
            "ma_trend": "多头排列",
            "boll_position": "下轨",
            "j": -5,
            "vol_ratio": 2.5,
            "daily_chg": 3.0,
        }

    @pytest.fixture
    def bearish_analysis(self):
        """看空分析数据"""
        return {
            "rsi": 82,
            "dif": -0.5,
            "dea": -0.3,
            "macd_cross": "死叉",
            "ma_trend": "空头排列",
            "boll_position": "上轨",
            "j": 110,
            "vol_ratio": 0.5,
            "daily_chg": -2.0,
        }

    def test_score_range(self, scorer, bullish_analysis):
        """评分应在 0-100"""
        result = scorer.score(bullish_analysis)
        assert 0 <= result["total"] <= 100

    def test_bullish_score_high(self, scorer, bullish_analysis):
        """看多数据评分应较高"""
        result = scorer.score(bullish_analysis, sentiment_score=50)
        assert result["total"] > 50

    def test_bearish_score_low(self, scorer, bearish_analysis):
        """看空数据评分应较低"""
        result = scorer.score(bearish_analysis, sentiment_score=-50)
        assert result["total"] < 50

    def test_score_components(self, scorer, bullish_analysis):
        """评分应包含三个维度"""
        result = scorer.score(bullish_analysis)
        assert "technical" in result
        assert "capital" in result
        assert "sentiment" in result

    def test_grade(self, scorer, bullish_analysis):
        """应生成评级"""
        result = scorer.score(bullish_analysis, sentiment_score=50)
        assert result["grade"] in ("A+", "A", "B+", "B", "C+", "C", "D")

    def test_suggestion(self, scorer, bullish_analysis):
        """应生成建议"""
        result = scorer.score(bullish_analysis)
        assert isinstance(result["suggestion"], str)
        assert len(result["suggestion"]) > 0

    def test_weights(self, scorer):
        """权重应总和为 1"""
        total = sum(scorer.weights.values())
        assert abs(total - 1.0) < 0.01

    def test_custom_weights(self):
        """自定义权重"""
        scorer = MultiDimensionScorer({
            "score_weights": {
                "technical": 0.5,
                "capital": 0.3,
                "sentiment": 0.2,
            }
        })
        assert scorer.weights["technical"] == 0.5
        assert scorer.weights["sentiment"] == 0.2

    def test_none_sentiment(self, scorer, bullish_analysis):
        """无情绪数据时应正常工作"""
        result = scorer.score(bullish_analysis, sentiment_score=None)
        assert "total" in result

    def test_technical_details(self, scorer, bullish_analysis):
        """技术面详情"""
        result = scorer.score(bullish_analysis)
        tech = result["technical"]
        assert "details" in tech
        assert "rsi" in tech["details"]
        assert "macd" in tech["details"]

    def test_grade_levels(self, scorer):
        """评级分级"""
        assert scorer._grade(85) == "A+"
        assert scorer._grade(75) == "A"
        assert scorer._grade(65) == "B+"
        assert scorer._grade(55) == "B"
        assert scorer._grade(45) == "C+"
        assert scorer._grade(35) == "C"
        assert scorer._grade(20) == "D"

    def test_bullish_beats_bearish(self, scorer, bullish_analysis, bearish_analysis):
        """看多分数应高于看空分数"""
        bull = scorer.score(bullish_analysis, sentiment_score=30)
        bear = scorer.score(bearish_analysis, sentiment_score=-30)
        assert bull["total"] > bear["total"]
