#!/usr/bin/env python3
"""
技术指标计算模块
包含 RSI、MACD、布林带、KDJ、ATR、OBV、WR、CCI、DMI 等 MyTT 风格指标
"""

import logging
from typing import Dict, Optional, Tuple

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)


class TechnicalIndicators:
    """技术指标计算引擎"""

    # ================================================================
    # 经典指标
    # ================================================================

    @staticmethod
    def RSI(close: pd.Series, period: int = 14) -> pd.Series:
        """RSI 相对强弱指标

        Args:
            close: 收盘价序列
            period: 计算周期，默认 14

        Returns:
            RSI 序列 (0-100)
        """
        delta = close.diff()
        gain = delta.where(delta > 0, 0.0).rolling(window=period, min_periods=period).mean()
        loss = (-delta.where(delta < 0, 0.0)).rolling(window=period, min_periods=period).mean()
        rs = gain / loss.replace(0, np.nan)
        rsi = 100 - (100 / (1 + rs))
        return rsi

    @staticmethod
    def MACD(
        close: pd.Series,
        fast: int = 12,
        slow: int = 26,
        signal: int = 9,
    ) -> Tuple[pd.Series, pd.Series, pd.Series]:
        """MACD 指标

        Returns:
            (DIF, DEA, MACD柱) 三元组
        """
        ema_fast = close.ewm(span=fast, adjust=False).mean()
        ema_slow = close.ewm(span=slow, adjust=False).mean()
        dif = ema_fast - ema_slow
        dea = dif.ewm(span=signal, adjust=False).mean()
        macd_bar = 2 * (dif - dea)
        return dif, dea, macd_bar

    @staticmethod
    def BOLL(
        close: pd.Series,
        period: int = 20,
        nbdev: float = 2.0,
    ) -> Tuple[pd.Series, pd.Series, pd.Series]:
        """布林带

        Returns:
            (upper, middle, lower)
        """
        middle = close.rolling(window=period).mean()
        std = close.rolling(window=period).std()
        upper = middle + nbdev * std
        lower = middle - nbdev * std
        return upper, middle, lower

    @staticmethod
    def KDJ(
        high: pd.Series,
        low: pd.Series,
        close: pd.Series,
        n: int = 9,
        m1: int = 3,
        m2: int = 3,
    ) -> Tuple[pd.Series, pd.Series, pd.Series]:
        """KDJ 随机指标

        Returns:
            (K, D, J)
        """
        lowest_low = low.rolling(window=n, min_periods=1).min()
        highest_high = high.rolling(window=n, min_periods=1).max()
        rsv = (close - lowest_low) / (highest_high - lowest_low).replace(0, np.nan) * 100

        k = rsv.ewm(com=m1 - 1, adjust=False).mean()
        d = k.ewm(com=m2 - 1, adjust=False).mean()
        j = 3 * k - 2 * d
        return k, d, j

    @staticmethod
    def ATR(
        high: pd.Series,
        low: pd.Series,
        close: pd.Series,
        period: int = 14,
    ) -> pd.Series:
        """ATR 平均真实波幅"""
        prev_close = close.shift(1)
        tr1 = high - low
        tr2 = (high - prev_close).abs()
        tr3 = (low - prev_close).abs()
        tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
        atr = tr.rolling(window=period, min_periods=1).mean()
        return atr

    @staticmethod
    def OBV(close: pd.Series, volume: pd.Series) -> pd.Series:
        """OBV 能量潮"""
        direction = close.diff().apply(lambda x: 1 if x > 0 else (-1 if x < 0 else 0))
        obv = (direction * volume).cumsum()
        return obv

    @staticmethod
    def WR(
        high: pd.Series,
        low: pd.Series,
        close: pd.Series,
        period: int = 14,
    ) -> pd.Series:
        """WR 威廉指标 (0~-100)"""
        highest = high.rolling(window=period, min_periods=1).max()
        lowest = low.rolling(window=period, min_periods=1).min()
        wr = (highest - close) / (highest - lowest).replace(0, np.nan) * (-100)
        return wr

    @staticmethod
    def CCI(
        high: pd.Series,
        low: pd.Series,
        close: pd.Series,
        period: int = 14,
    ) -> pd.Series:
        """CCI 商品路径指标"""
        tp = (high + low + close) / 3
        ma = tp.rolling(window=period).mean()
        md = tp.rolling(window=period).apply(lambda x: np.abs(x - x.mean()).mean(), raw=True)
        cci = (tp - ma) / (0.015 * md.replace(0, np.nan))
        return cci

    @staticmethod
    def DMI(
        high: pd.Series,
        low: pd.Series,
        close: pd.Series,
        period: int = 14,
    ) -> Tuple[pd.Series, pd.Series, pd.Series]:
        """DMI 趋向指标

        Returns:
            (PDI, MDI, ADX)
        """
        # True Range
        prev_close = close.shift(1)
        tr1 = high - low
        tr2 = (high - prev_close).abs()
        tr3 = (low - prev_close).abs()
        tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)

        # 方向移动
        up_move = high - high.shift(1)
        down_move = low.shift(1) - low

        plus_dm = up_move.where((up_move > down_move) & (up_move > 0), 0.0)
        minus_dm = down_move.where((down_move > up_move) & (down_move > 0), 0.0)

        atr = tr.rolling(window=period, min_periods=1).mean()
        plus_di = 100 * plus_dm.rolling(window=period, min_periods=1).mean() / atr.replace(0, np.nan)
        minus_di = 100 * minus_dm.rolling(window=period, min_periods=1).mean() / atr.replace(0, np.nan)

        dx = 100 * (plus_di - minus_di).abs() / (plus_di + minus_di).replace(0, np.nan)
        adx = dx.rolling(window=period, min_periods=1).mean()

        return plus_di, minus_di, adx

    # ================================================================
    # 均线系列
    # ================================================================

    @staticmethod
    def MA(series: pd.Series, period: int) -> pd.Series:
        """简单移动平均"""
        return series.rolling(window=period).mean()

    @staticmethod
    def EMA(series: pd.Series, period: int) -> pd.Series:
        """指数移动平均"""
        return series.ewm(span=period, adjust=False).mean()

    # ================================================================
    # 复合判断
    # ================================================================

    @staticmethod
    def detect_ma_trend(close: pd.Series) -> str:
        """检测均线趋势排列

        Returns:
            '多头排列' / '空头排列' / '震荡' / '数据不足'
        """
        if len(close) < 60:
            return "数据不足"

        ma5 = close.rolling(5).mean().iloc[-1]
        ma10 = close.rolling(10).mean().iloc[-1]
        ma20 = close.rolling(20).mean().iloc[-1]
        ma60 = close.rolling(60).mean().iloc[-1]

        if ma5 > ma10 > ma20 > ma60:
            return "多头排列"
        elif ma5 < ma10 < ma20 < ma60:
            return "空头排列"
        return "震荡"

    @staticmethod
    def detect_macd_cross(dif: pd.Series, dea: pd.Series) -> Optional[str]:
        """检测 MACD 金叉 / 死叉

        Returns:
            '金叉' / '死叉' / None
        """
        if len(dif) < 2 or len(dea) < 2:
            return None
        prev_diff = dif.iloc[-2] - dea.iloc[-2]
        curr_diff = dif.iloc[-1] - dea.iloc[-1]
        if prev_diff < 0 and curr_diff > 0:
            return "金叉"
        elif prev_diff > 0 and curr_diff < 0:
            return "死叉"
        return None

    @staticmethod
    def boll_position(close: pd.Series, upper: pd.Series, lower: pd.Series) -> str:
        """判断价格在布林带中的位置

        Returns:
            '上轨' / '下轨' / '中间'
        """
        price = close.iloc[-1]
        up = upper.iloc[-1]
        lo = lower.iloc[-1]
        if price > up * 0.98:
            return "上轨"
        elif price < lo * 1.02:
            return "下轨"
        return "中间"

    @staticmethod
    def volume_ratio(volume: pd.Series, period: int = 20) -> float:
        """成交量比（当前 / N日均值）"""
        avg = volume.rolling(period).mean().iloc[-1]
        if avg > 0:
            return volume.iloc[-1] / avg
        return 1.0

    # ================================================================
    # 批量计算
    # ================================================================

    @classmethod
    def compute_all(cls, df: pd.DataFrame) -> Dict[str, object]:
        """一次性计算所有指标

        Args:
            df: 含 Open/High/Low/Close/Volume 的 DataFrame

        Returns:
            包含各指标最新值的字典
        """
        close = df["Close"]
        high = df["High"]
        low = df["Low"]
        volume = df["Volume"]

        rsi_s = cls.RSI(close)
        dif, dea, macd_bar = cls.MACD(close)
        upper, middle, lower = cls.BOLL(close)
        k, d, j = cls.KDJ(high, low, close)
        atr_s = cls.ATR(high, low, close)
        obv_s = cls.OBV(close, volume)
        wr_s = cls.WR(high, low, close)
        cci_s = cls.CCI(high, low, close)
        pdi, mdi, adx = cls.DMI(high, low, close)

        macd_cross = cls.detect_macd_cross(dif, dea)
        bb_pos = cls.boll_position(close, upper, lower)
        ma_trend = cls.detect_ma_trend(close)
        vol_ratio = cls.volume_ratio(volume)

        return {
            # 标量（最新值）
            "rsi": _safe_last(rsi_s),
            "dif": _safe_last(dif),
            "dea": _safe_last(dea),
            "macd_bar": _safe_last(macd_bar),
            "macd_cross": macd_cross,
            "boll_upper": _safe_last(upper),
            "boll_middle": _safe_last(middle),
            "boll_lower": _safe_last(lower),
            "boll_position": bb_pos,
            "k": _safe_last(k),
            "d": _safe_last(d),
            "j": _safe_last(j),
            "atr": _safe_last(atr_s),
            "obv": _safe_last(obv_s),
            "wr": _safe_last(wr_s),
            "cci": _safe_last(cci_s),
            "pdi": _safe_last(pdi),
            "mdi": _safe_last(mdi),
            "adx": _safe_last(adx),
            "ma_trend": ma_trend,
            "vol_ratio": round(vol_ratio, 2),
            # 序列（用于可视化）
            "rsi_series": rsi_s,
            "dif_series": dif,
            "dea_series": dea,
            "macd_bar_series": macd_bar,
            "boll_upper_series": upper,
            "boll_middle_series": middle,
            "boll_lower_series": lower,
            "k_series": k,
            "d_series": d,
            "j_series": j,
            "atr_series": atr_s,
            "obv_series": obv_s,
        }


def _safe_last(series: pd.Series) -> float:
    """安全取序列最后一个值"""
    if series is None or series.empty:
        return float("nan")
    val = series.iloc[-1]
    if pd.isna(val):
        return float("nan")
    return round(float(val), 4)
