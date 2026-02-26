#!/usr/bin/env python3
"""回测模块测试"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import numpy as np
import pandas as pd
import pytest

from backtest.engine import BacktestEngine
from backtest.strategies import (
    RSIStrategy, MACDStrategy, BollingerStrategy, ComboStrategy,
    get_strategy, STRATEGY_REGISTRY,
)
from backtest.report import BacktestReport


# ==================== 测试数据 ====================

def _make_backtest_data(n: int = 200, seed: int = 42) -> pd.DataFrame:
    """生成回测数据"""
    np.random.seed(seed)
    base = 10
    returns = np.random.normal(0.001, 0.015, n)
    close = base * np.cumprod(1 + returns)

    high = close * (1 + np.abs(np.random.normal(0, 0.008, n)))
    low = close * (1 - np.abs(np.random.normal(0, 0.008, n)))
    open_ = close * (1 + np.random.normal(0, 0.005, n))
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
def bt_data():
    return _make_backtest_data()


# ==================== 策略注册测试 ====================

class TestStrategyRegistry:
    def test_get_strategy(self):
        """测试策略获取"""
        for name in ["rsi", "macd", "bollinger", "combo"]:
            cls = get_strategy(name)
            assert cls is not None

    def test_unknown_strategy(self):
        """未知策略应抛异常"""
        with pytest.raises(ValueError):
            get_strategy("nonexistent")

    def test_registry_completeness(self):
        """注册表应包含4个策略"""
        assert len(STRATEGY_REGISTRY) == 4

    def test_registry_keys(self):
        """注册表应包含正确的键"""
        assert "rsi" in STRATEGY_REGISTRY
        assert "macd" in STRATEGY_REGISTRY
        assert "bollinger" in STRATEGY_REGISTRY
        assert "combo" in STRATEGY_REGISTRY


# ==================== 引擎测试 ====================

class TestBacktestEngine:
    def test_run_rsi(self, bt_data):
        """RSI 策略回测应正常运行"""
        engine = BacktestEngine()
        result = engine.run(bt_data, strategy="rsi")
        assert "summary" in result
        assert "stats" in result
        assert isinstance(result["summary"]["return_pct"], float)

    def test_run_macd(self, bt_data):
        """MACD 策略回测"""
        engine = BacktestEngine()
        result = engine.run(bt_data, strategy="macd")
        assert "summary" in result

    def test_run_bollinger(self, bt_data):
        """布林带策略回测"""
        engine = BacktestEngine()
        result = engine.run(bt_data, strategy="bollinger")
        assert "summary" in result

    def test_run_combo(self, bt_data):
        """组合策略回测"""
        engine = BacktestEngine()
        result = engine.run(bt_data, strategy="combo")
        assert "summary" in result

    def test_run_all_strategies(self, bt_data):
        """所有策略对比"""
        engine = BacktestEngine()
        results = engine.run_all_strategies(bt_data)
        assert len(results) == 4
        for name in STRATEGY_REGISTRY:
            assert name in results

    def test_prepare_data(self, bt_data):
        """数据准备应正确处理列名"""
        engine = BacktestEngine()
        prepared = engine._prepare_data(bt_data)
        assert "Open" in prepared.columns
        assert "Close" in prepared.columns
        assert isinstance(prepared.index, pd.DatetimeIndex)

    def test_summary_keys(self, bt_data):
        """摘要应包含所有关键指标"""
        engine = BacktestEngine()
        result = engine.run(bt_data, strategy="rsi")
        summary = result["summary"]
        expected_keys = [
            "return_pct", "annual_return_pct", "sharpe_ratio",
            "max_drawdown_pct", "win_rate_pct", "total_trades",
            "buy_hold_return_pct", "final_equity",
        ]
        for key in expected_keys:
            assert key in summary, f"缺少: {key}"

    def test_invalid_strategy_raises(self, bt_data):
        """无效策略应抛 ValueError"""
        engine = BacktestEngine()
        with pytest.raises(ValueError):
            engine.run(bt_data, strategy="nonexistent")


# ==================== 报告测试 ====================

class TestBacktestReport:
    def test_format_summary(self, bt_data):
        """报告格式化"""
        engine = BacktestEngine()
        result = engine.run(bt_data, strategy="rsi")
        report = BacktestReport.format_summary(result["summary"], "RSI", "沪深300")
        assert "回测报告" in report
        assert "沪深300" in report
        assert "RSI" in report

    def test_format_comparison(self, bt_data):
        """对比报告"""
        engine = BacktestEngine()
        results = engine.run_all_strategies(bt_data)
        report = BacktestReport.format_comparison(results, "沪深300")
        assert "对比" in report
        assert "最佳策略" in report

    def test_format_error(self):
        """错误结果格式化"""
        report = BacktestReport.format_summary({"error": "测试错误"}, "test")
        assert "失败" in report
