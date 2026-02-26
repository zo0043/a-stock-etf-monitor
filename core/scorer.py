#!/usr/bin/env python3
"""
多维度评分系统
综合技术面、资金面、情绪面给出 ETF 投资评分
"""

import logging
from typing import Dict, Optional

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)


class MultiDimensionScorer:
    """多维度评分卡"""

    # 默认权重配置
    DEFAULT_WEIGHTS = {
        "technical": 0.40,   # 技术面
        "capital": 0.30,     # 资金面
        "sentiment": 0.30,   # 情绪面
    }

    def __init__(self, config: dict):
        self.config = config
        weights_cfg = config.get("score_weights", {})
        self.weights = {
            "technical": weights_cfg.get("technical", self.DEFAULT_WEIGHTS["technical"]),
            "capital": weights_cfg.get("capital", self.DEFAULT_WEIGHTS["capital"]),
            "sentiment": weights_cfg.get("sentiment", self.DEFAULT_WEIGHTS["sentiment"]),
        }

    def score(
        self,
        analysis: Dict,
        sentiment_score: Optional[float] = None,
        fund_flow: Optional[Dict] = None,
    ) -> Dict:
        """计算综合评分

        Args:
            analysis: ETFAnalyzer.analyze() 返回的结果
            sentiment_score: 新闻情绪评分 (-100~+100)，None 则用 0
            fund_flow: 资金流向数据

        Returns:
            评分详情字典
        """
        tech = self._score_technical(analysis)
        capital = self._score_capital(analysis, fund_flow)
        sentiment = self._score_sentiment(sentiment_score)

        total = (
            tech["total"] * self.weights["technical"]
            + capital["total"] * self.weights["capital"]
            + sentiment["total"] * self.weights["sentiment"]
        )

        return {
            "total": round(total, 1),
            "technical": tech,
            "capital": capital,
            "sentiment": sentiment,
            "weights": self.weights,
            "grade": self._grade(total),
            "suggestion": self._suggestion(total),
        }

    # ------------------------------------------------------------------
    # 技术面评分 (0-100)
    # ------------------------------------------------------------------

    @staticmethod
    def _score_technical(a: Dict) -> Dict:
        """技术面子评分"""
        scores: Dict[str, float] = {}

        # RSI (20分满)
        rsi = a.get("rsi", 50)
        if pd.isna(rsi):
            rsi = 50
        if rsi < 30:
            scores["rsi"] = 18 + (30 - rsi) / 30 * 2
        elif rsi < 45:
            scores["rsi"] = 14 + (45 - rsi) / 15 * 4
        elif rsi < 55:
            scores["rsi"] = 10
        elif rsi < 70:
            scores["rsi"] = 10 - (rsi - 55) / 15 * 6
        else:
            scores["rsi"] = max(0, 4 - (rsi - 70) / 30 * 4)
        scores["rsi"] = min(20, max(0, scores["rsi"]))

        # MACD (20分)
        macd_cross = a.get("macd_cross")
        dif = a.get("dif", 0)
        dea = a.get("dea", 0)
        if pd.isna(dif):
            dif = 0
        if pd.isna(dea):
            dea = 0

        if macd_cross == "金叉":
            scores["macd"] = 20
        elif macd_cross == "死叉":
            scores["macd"] = 2
        elif dif > dea:
            scores["macd"] = 14
        else:
            scores["macd"] = 6
        scores["macd"] = min(20, max(0, scores["macd"]))

        # 均线趋势 (20分)
        trend = a.get("ma_trend", "震荡")
        if trend == "多头排列":
            scores["ma_trend"] = 20
        elif trend == "空头排列":
            scores["ma_trend"] = 2
        else:
            scores["ma_trend"] = 10

        # 布林带位置 (20分)
        bb = a.get("boll_position", "中间")
        if bb == "下轨":
            scores["boll"] = 18
        elif bb == "上轨":
            scores["boll"] = 4
        else:
            scores["boll"] = 12

        # KDJ (20分)
        j = a.get("j", 50)
        if pd.isna(j):
            j = 50
        if j < 0:
            scores["kdj"] = 18
        elif j < 20:
            scores["kdj"] = 16
        elif j < 80:
            scores["kdj"] = 10
        elif j < 100:
            scores["kdj"] = 4
        else:
            scores["kdj"] = 2

        total = sum(scores.values())
        return {"total": round(total, 1), "details": scores}

    # ------------------------------------------------------------------
    # 资金面评分 (0-100)
    # ------------------------------------------------------------------

    @staticmethod
    def _score_capital(a: Dict, fund_flow: Optional[Dict]) -> Dict:
        """资金面子评分"""
        scores: Dict[str, float] = {}

        # 成交量比 (50分)
        vol_ratio = a.get("vol_ratio", 1.0)
        daily_chg = a.get("daily_chg", 0)

        if vol_ratio > 2 and daily_chg > 0:
            scores["volume"] = 45
        elif vol_ratio > 1.5 and daily_chg > 0:
            scores["volume"] = 35
        elif vol_ratio > 2 and daily_chg < -1:
            scores["volume"] = 10
        elif vol_ratio < 0.5:
            scores["volume"] = 15  # 缩量，观望
        else:
            scores["volume"] = 25

        # 资金流向 (50分)
        if fund_flow and fund_flow.get("net_inflow") is not None:
            inflow = fund_flow["net_inflow"]
            if inflow > 1e8:       # 净流入 > 1亿
                scores["fund_flow"] = 45
            elif inflow > 5e7:
                scores["fund_flow"] = 38
            elif inflow > 0:
                scores["fund_flow"] = 30
            elif inflow > -5e7:
                scores["fund_flow"] = 20
            else:
                scores["fund_flow"] = 8
        else:
            scores["fund_flow"] = 25  # 无数据，中性

        total = sum(scores.values())
        return {"total": round(total, 1), "details": scores}

    # ------------------------------------------------------------------
    # 情绪面评分 (0-100)
    # ------------------------------------------------------------------

    @staticmethod
    def _score_sentiment(score: Optional[float]) -> Dict:
        """情绪面子评分"""
        if score is None:
            score = 0.0

        # 将 -100~+100 映射到 0~100
        mapped = (score + 100) / 2  # -> 0~100
        mapped = max(0, min(100, mapped))

        return {
            "total": round(mapped, 1),
            "details": {"news_sentiment": round(mapped, 1)},
            "raw_score": score,
        }

    # ------------------------------------------------------------------
    # 评级与建议
    # ------------------------------------------------------------------

    @staticmethod
    def _grade(total: float) -> str:
        """评级"""
        if total >= 80:
            return "A+"
        elif total >= 70:
            return "A"
        elif total >= 60:
            return "B+"
        elif total >= 50:
            return "B"
        elif total >= 40:
            return "C+"
        elif total >= 30:
            return "C"
        else:
            return "D"

    @staticmethod
    def _suggestion(total: float) -> str:
        """投资建议"""
        if total >= 75:
            return "强烈推荐关注，多重信号看好"
        elif total >= 60:
            return "值得关注，可逢低布局"
        elif total >= 45:
            return "中性偏多，观望为主"
        elif total >= 30:
            return "偏弱，谨慎操作"
        else:
            return "多重利空，建议回避"
