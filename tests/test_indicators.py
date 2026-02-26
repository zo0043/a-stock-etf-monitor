#!/usr/bin/env python3
"""技术指标计算测试"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import numpy as np
import pandas as pd
import pytest

from core.indicators import TechnicalIndicators


# ==================== 测试数据 ====================

def _make_price_data(n: int = 100, seed: int = 42) -> pd.DataFrame:
    """生成模拟价格数据"""
    np.random.seed(seed)
    base = 100
    returns = np.random.normal(0.001, 0.02, n)
    close = base * np.cumprod(1 + returns)

    high = close * (1 + np.abs(np.random.normal(0, 0.01, n)))
    low = close * (1 - np.abs(np.random.normal(0, 0.01, n)))
    open_ = (high + low) / 2
    volume = np.random.randint(1e6, 1e8, n).astype(float)

    df = pd.DataFrame({
        "Open": open_,
        "High": high,
        "Low": low,
        "Close": close,
        "Volume": volume,
    }, index=pd.date_range("2024-01-01", periods=n))
    return df


@pytest.fixture
def price_data():
    return _make_price_data()


# ==================== RSI 测试 ====================

class TestRSI:
    def test_rsi_range(self, price_data):
        """RSI 应在 0-100 之间"""
        rsi = TechnicalIndicators.RSI(price_data["Close"])
        valid = rsi.dropna()
        assert (valid >= 0).all() and (valid <= 100).all()

    def test_rsi_period(self, price_data):
        """不同周期应产生不同结果"""
        rsi14 = TechnicalIndicators.RSI(price_data["Close"], 14)
        rsi7 = TechnicalIndicators.RSI(price_data["Close"], 7)
        # 不同周期最终值应不同
        assert abs(rsi14.dropna().iloc[-1] - rsi7.dropna().iloc[-1]) > 0.01

    def test_rsi_length(self, price_data):
        """输出长度应与输入一致"""
        rsi = TechnicalIndicators.RSI(price_data["Close"])
        assert len(rsi) == len(price_data)

    def test_rsi_has_nan(self, price_data):
        """前几个值应为 NaN（需要预热）"""
        rsi = TechnicalIndicators.RSI(price_data["Close"], 14)
        assert rsi.iloc[:13].isna().all()


# ==================== MACD 测试 ====================

class TestMACD:
    def test_macd_components(self, price_data):
        """MACD 应返回三个序列"""
        dif, dea, bar = TechnicalIndicators.MACD(price_data["Close"])
        assert len(dif) == len(price_data)
        assert len(dea) == len(price_data)
        assert len(bar) == len(price_data)

    def test_macd_bar_formula(self, price_data):
        """MACD 柱 = 2 * (DIF - DEA)"""
        dif, dea, bar = TechnicalIndicators.MACD(price_data["Close"])
        expected = 2 * (dif - dea)
        pd.testing.assert_series_equal(bar, expected, check_names=False)

    def test_macd_cross_detection(self, price_data):
        """测试金叉/死叉检测"""
        dif, dea, _ = TechnicalIndicators.MACD(price_data["Close"])
        result = TechnicalIndicators.detect_macd_cross(dif, dea)
        assert result in ("金叉", "死叉", None)


# ==================== 布林带测试 ====================

class TestBOLL:
    def test_boll_bands(self, price_data):
        """上轨 > 中轨 > 下轨"""
        upper, middle, lower = TechnicalIndicators.BOLL(price_data["Close"])
        valid_idx = upper.dropna().index
        assert (upper[valid_idx] >= middle[valid_idx]).all()
        assert (middle[valid_idx] >= lower[valid_idx]).all()


# ==================== KDJ 测试 ====================

class TestKDJ:
    def test_kdj_output(self, price_data):
        """KDJ 应返回三个序列"""
        k, d, j = TechnicalIndicators.KDJ(
            price_data["High"], price_data["Low"], price_data["Close"]
        )
        assert len(k) == len(price_data)
        assert len(d) == len(price_data)
        assert len(j) == len(price_data)

    def test_j_formula(self, price_data):
        """J = 3K - 2D"""
        k, d, j = TechnicalIndicators.KDJ(
            price_data["High"], price_data["Low"], price_data["Close"]
        )
        expected = 3 * k - 2 * d
        pd.testing.assert_series_equal(j, expected, check_names=False)


# ==================== ATR 测试 ====================

class TestATR:
    def test_atr_positive(self, price_data):
        """ATR 应为正数"""
        atr = TechnicalIndicators.ATR(
            price_data["High"], price_data["Low"], price_data["Close"]
        )
        valid = atr.dropna()
        assert (valid >= 0).all()


# ==================== OBV 测试 ====================

class TestOBV:
    def test_obv_output(self, price_data):
        """OBV 长度应正确"""
        obv = TechnicalIndicators.OBV(price_data["Close"], price_data["Volume"])
        assert len(obv) == len(price_data)


# ==================== WR 测试 ====================

class TestWR:
    def test_wr_range(self, price_data):
        """WR 应在 -100~0"""
        wr = TechnicalIndicators.WR(
            price_data["High"], price_data["Low"], price_data["Close"]
        )
        valid = wr.dropna()
        assert (valid <= 0).all() and (valid >= -100).all()


# ==================== CCI 测试 ====================

class TestCCI:
    def test_cci_output(self, price_data):
        """CCI 长度正确"""
        cci = TechnicalIndicators.CCI(
            price_data["High"], price_data["Low"], price_data["Close"]
        )
        assert len(cci) == len(price_data)


# ==================== DMI 测试 ====================

class TestDMI:
    def test_dmi_output(self, price_data):
        """DMI 应返回三个序列"""
        pdi, mdi, adx = TechnicalIndicators.DMI(
            price_data["High"], price_data["Low"], price_data["Close"]
        )
        assert len(pdi) == len(price_data)
        assert len(mdi) == len(price_data)
        assert len(adx) == len(price_data)


# ==================== 综合计算 ====================

class TestComputeAll:
    def test_compute_all_keys(self, price_data):
        """compute_all 应返回所有指标"""
        result = TechnicalIndicators.compute_all(price_data)
        expected_keys = [
            "rsi", "dif", "dea", "macd_bar", "macd_cross",
            "boll_upper", "boll_middle", "boll_lower", "boll_position",
            "k", "d", "j", "atr", "obv", "wr", "cci",
            "pdi", "mdi", "adx", "ma_trend", "vol_ratio",
        ]
        for key in expected_keys:
            assert key in result, f"缺少指标: {key}"

    def test_compute_all_series(self, price_data):
        """compute_all 应包含序列数据"""
        result = TechnicalIndicators.compute_all(price_data)
        assert "rsi_series" in result
        assert "dif_series" in result


class TestMATrend:
    def test_trend_types(self, price_data):
        """均线趋势应返回有效值"""
        trend = TechnicalIndicators.detect_ma_trend(price_data["Close"])
        assert trend in ("多头排列", "空头排列", "震荡", "数据不足")

    def test_short_data(self):
        """短数据应返回'数据不足'"""
        short = pd.Series([1, 2, 3])
        assert TechnicalIndicators.detect_ma_trend(short) == "数据不足"
