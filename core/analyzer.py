#!/usr/bin/env python3
"""
ETF 分析引擎
整合数据获取 + 技术指标，生成买卖信号和风险评估
"""

import logging
from typing import Dict, List, Optional

import pandas as pd

from .data import DataFetcher
from .indicators import TechnicalIndicators

logger = logging.getLogger(__name__)


class ETFAnalyzer:
    """ETF 综合分析引擎"""

    def __init__(self, config: dict):
        self.config = config
        self.fetcher = DataFetcher(config)
        self.indicators = TechnicalIndicators()

    def analyze(
        self,
        ticker: str,
        name: str = "",
        period: str = "6mo",
    ) -> Optional[Dict]:
        """分析单个 ETF

        Args:
            ticker: Yahoo Finance 格式代码 (510300.SS)
            name: ETF 名称
            period: 分析数据时间跨度

        Returns:
            分析结果字典，包含价格/指标/风险/信号
        """
        hist = self.fetcher.get_etf_history(ticker, period=period)
        if hist is None or len(hist) < 20:
            logger.warning("数据不足: %s (需要 >=20 条)", ticker)
            return None

        return self._analyze_dataframe(hist, ticker, name)

    def analyze_by_date(
        self,
        ticker: str,
        name: str,
        start: str,
        end: str,
    ) -> Optional[Dict]:
        """按日期范围分析"""
        hist = self.fetcher.get_etf_history_by_date(ticker, start, end)
        if hist is None or len(hist) < 20:
            return None
        return self._analyze_dataframe(hist, ticker, name)

    def scan_all(self, push: bool = False) -> List[Dict]:
        """扫描所有 ETF

        Returns:
            分析结果列表
        """
        etf_list = self.config.get("etf_list", {})
        results: List[Dict] = []

        for ticker, info in etf_list.items():
            r = self.analyze(ticker, info.get("name", ticker))
            if r:
                r["category"] = info.get("category", "")
                results.append(r)

        return results

    # ------------------------------------------------------------------
    # 内部实现
    # ------------------------------------------------------------------

    def _analyze_dataframe(
        self,
        hist: pd.DataFrame,
        ticker: str,
        name: str,
    ) -> Dict:
        """对 DataFrame 执行完整分析"""
        close = hist["Close"]
        volume = hist["Volume"]

        # 基础价格信息
        price = float(close.iloc[-1])
        prev = float(close.iloc[-2])
        daily_chg = ((price - prev) / prev) * 100

        # 计算所有指标
        ind = self.indicators.compute_all(hist)

        # 生成信号
        alerts, opportunities = self._generate_signals(ind, daily_chg, close, volume)

        # 风险评分
        risk = self._calculate_risk(ind, daily_chg, alerts)

        result = {
            "ticker": ticker,
            "name": name,
            "price": round(price, 3),
            "daily_chg": round(daily_chg, 2),
            "risk": risk,
            "alerts": alerts,
            "opportunities": opportunities,
            # 历史数据引用（可选，用于回测/可视化）
            "history": hist,
        }
        # 合并标量指标
        for key in [
            "rsi", "dif", "dea", "macd_bar", "macd_cross",
            "boll_upper", "boll_middle", "boll_lower", "boll_position",
            "k", "d", "j", "atr", "obv", "wr", "cci",
            "pdi", "mdi", "adx", "ma_trend", "vol_ratio",
        ]:
            result[key] = ind.get(key)

        # 保留指标序列用于图表
        result["_series"] = {
            k: v for k, v in ind.items() if k.endswith("_series")
        }

        return result

    @staticmethod
    def _generate_signals(
        ind: Dict,
        daily_chg: float,
        close: pd.Series,
        volume: pd.Series,
    ) -> tuple:
        """生成买卖信号"""
        alerts: List[str] = []
        opportunities: List[str] = []
        rsi = ind.get("rsi", 50)
        macd_cross = ind.get("macd_cross")
        bb_pos = ind.get("boll_position", "中间")
        ma_trend = ind.get("ma_trend", "震荡")
        vol_ratio = ind.get("vol_ratio", 1.0)

        # RSI
        if not pd.isna(rsi):
            if rsi > 80:
                alerts.append(f"RSI极度超买({rsi:.0f})")
            elif rsi > 70:
                alerts.append(f"RSI超买({rsi:.0f})")
            elif rsi < 20:
                opportunities.append(f"RSI极度超卖({rsi:.0f})")
            elif rsi < 30:
                opportunities.append(f"RSI超卖({rsi:.0f})")

        # MACD
        if macd_cross == "死叉":
            alerts.append("MACD死叉")
        elif macd_cross == "金叉":
            opportunities.append("MACD金叉")

        # 布林带
        if bb_pos == "上轨":
            alerts.append("触及布林上轨")
        elif bb_pos == "下轨" and daily_chg > 0:
            opportunities.append("布林下轨反弹")

        # 成交量
        if vol_ratio > 2 and daily_chg < -2:
            alerts.append(f"放量下跌({vol_ratio:.1f}x)")
        elif vol_ratio > 2 and daily_chg > 2:
            opportunities.append(f"放量上涨({vol_ratio:.1f}x)")

        # 均线趋势
        if ma_trend == "多头排列":
            opportunities.append("多头排列")
        elif ma_trend == "空头排列":
            alerts.append("空头排列")

        # KDJ
        k_val = ind.get("k", 50)
        d_val = ind.get("d", 50)
        j_val = ind.get("j", 50)
        if not pd.isna(j_val):
            if j_val > 100:
                alerts.append(f"KDJ超买(J={j_val:.0f})")
            elif j_val < 0:
                opportunities.append(f"KDJ超卖(J={j_val:.0f})")

        # CCI
        cci_val = ind.get("cci", 0)
        if not pd.isna(cci_val):
            if cci_val > 200:
                alerts.append(f"CCI极高({cci_val:.0f})")
            elif cci_val < -200:
                opportunities.append(f"CCI极低({cci_val:.0f})")

        # 20日线突破
        if len(close) >= 22:
            ma20 = close.rolling(20).mean()
            price = close.iloc[-1]
            prev_price = close.iloc[-2]
            ma20_now = ma20.iloc[-1]
            ma20_prev = ma20.iloc[-2]
            if not pd.isna(ma20_now) and not pd.isna(ma20_prev):
                if price < ma20_now and prev_price > ma20_prev:
                    alerts.append("跌破20日线")
                elif price > ma20_now and prev_price < ma20_prev:
                    opportunities.append("突破20日线")

        return alerts, opportunities

    @staticmethod
    def _calculate_risk(ind: Dict, daily_chg: float, alerts: List[str]) -> int:
        """计算风险评分 (0-100)"""
        risk = 0
        rsi = ind.get("rsi", 50)

        # RSI 超买
        if not pd.isna(rsi):
            if rsi > 80:
                risk += 40
            elif rsi > 70:
                risk += 25

        # MACD 死叉
        if ind.get("macd_cross") == "死叉":
            risk += 30

        # 布林上轨
        if ind.get("boll_position") == "上轨":
            risk += 15

        # 放量下跌
        vol_r = ind.get("vol_ratio", 1.0)
        if vol_r > 2 and daily_chg < -2:
            risk += 30

        # 空头排列
        if ind.get("ma_trend") == "空头排列":
            risk += 20

        # KDJ 超买
        j_val = ind.get("j", 50)
        if not pd.isna(j_val) and j_val > 100:
            risk += 10

        return min(risk, 100)
