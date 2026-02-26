#!/usr/bin/env python3
"""集成测试 - 模块间协作"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import numpy as np
import pandas as pd
import pytest
from unittest.mock import patch, MagicMock

from core.data import DataFetcher
from core.indicators import TechnicalIndicators
from core.analyzer import ETFAnalyzer
from core.scorer import MultiDimensionScorer
from backtest.engine import BacktestEngine
from backtest.report import BacktestReport
from sentiment.analyzer import SentimentAnalyzer
from notification.bark import BarkNotifier


# ==================== 模拟数据 ====================

def _mock_history(n: int = 100) -> pd.DataFrame:
    """模拟行情数据"""
    np.random.seed(42)
    base = 4.0
    returns = np.random.normal(0.001, 0.015, n)
    close = base * np.cumprod(1 + returns)
    high = close * (1 + np.abs(np.random.normal(0, 0.008, n)))
    low = close * (1 - np.abs(np.random.normal(0, 0.008, n)))
    open_ = (high + low) / 2
    volume = np.random.randint(1e6, 1e8, n).astype(float)

    return pd.DataFrame({
        "Open": open_,
        "High": high,
        "Low": low,
        "Close": close,
        "Volume": volume,
    }, index=pd.date_range("2024-01-01", periods=n))


@pytest.fixture
def mock_config():
    return {
        "bark_key": "test_key",
        "etf_list": {
            "510300.SS": {"name": "沪深300", "category": "宽基"},
        },
    }


# ==================== 数据 → 指标 → 分析 流水线 ====================

class TestPipeline:
    def test_data_to_indicators(self):
        """数据 → 技术指标"""
        df = _mock_history()
        result = TechnicalIndicators.compute_all(df)
        assert "rsi" in result
        assert not pd.isna(result["rsi"])

    @patch.object(DataFetcher, "get_etf_history")
    def test_analyzer_pipeline(self, mock_hist, mock_config):
        """数据 → 分析 → 信号"""
        mock_hist.return_value = _mock_history()
        analyzer = ETFAnalyzer(mock_config)
        result = analyzer.analyze("510300.SS", "沪深300")

        assert result is not None
        assert "price" in result
        assert "risk" in result
        assert "rsi" in result
        assert isinstance(result["alerts"], list)
        assert isinstance(result["opportunities"], list)

    @patch.object(DataFetcher, "get_etf_history")
    def test_analyzer_to_scorer(self, mock_hist, mock_config):
        """分析 → 评分"""
        mock_hist.return_value = _mock_history()
        analyzer = ETFAnalyzer(mock_config)
        result = analyzer.analyze("510300.SS", "沪深300")

        scorer = MultiDimensionScorer(mock_config)
        score = scorer.score(result, sentiment_score=10)
        assert 0 <= score["total"] <= 100
        assert score["grade"] in ("A+", "A", "B+", "B", "C+", "C", "D")

    def test_data_to_backtest(self):
        """数据 → 回测"""
        df = _mock_history(200)
        engine = BacktestEngine()
        result = engine.run(df, strategy="rsi")
        assert "summary" in result
        assert isinstance(result["summary"]["return_pct"], float)

    def test_backtest_to_report(self):
        """回测 → 报告"""
        df = _mock_history(200)
        engine = BacktestEngine()
        result = engine.run(df, strategy="rsi")
        report = BacktestReport.format_summary(result["summary"], "RSI", "沪深300")
        assert isinstance(report, str)
        assert "沪深300" in report


# ==================== 通知集成 ====================

class TestNotification:
    @patch("urllib.request.urlopen")
    def test_bark_push(self, mock_urlopen, mock_config):
        """Bark 推送 mock"""
        mock_resp = MagicMock()
        mock_resp.read.return_value = b'{"code": 200}'
        mock_resp.__enter__ = MagicMock(return_value=mock_resp)
        mock_resp.__exit__ = MagicMock(return_value=False)
        mock_urlopen.return_value = mock_resp

        notifier = BarkNotifier(mock_config)
        assert notifier.send("测试标题", "测试内容")

    def test_bark_no_key(self):
        """无 key 应返回 False"""
        notifier = BarkNotifier({"bark_key": ""})
        assert not notifier.send("标题", "内容")


# ==================== DataFetcher 工具方法 ====================

class TestDataFetcherUtils:
    def test_ticker_to_code(self):
        assert DataFetcher.ticker_to_code("510300.SS") == "510300"
        assert DataFetcher.ticker_to_code("159915.SZ") == "159915"

    def test_code_to_ticker(self):
        assert DataFetcher.code_to_ticker("510300") == "510300.SS"
        assert DataFetcher.code_to_ticker("159915") == "159915.SZ"
        assert DataFetcher.code_to_ticker("510300.SS") == "510300.SS"


# ==================== 完整流水线 ====================

class TestFullPipeline:
    @patch.object(DataFetcher, "get_etf_history")
    def test_full_analysis_pipeline(self, mock_hist, mock_config):
        """完整分析流水线: 数据 → 指标 → 分析 → 情绪 → 评分"""
        mock_hist.return_value = _mock_history()

        # 1. 分析
        analyzer = ETFAnalyzer(mock_config)
        analysis = analyzer.analyze("510300.SS", "沪深300")
        assert analysis is not None

        # 2. 情绪（mock，不调用网络）
        sa = SentimentAnalyzer(mock_config)
        sentiment = sa.analyze_news_list([
            {"title": "利好政策出台", "content": "降准降息"},
            {"title": "市场信心恢复", "content": "资金流入"},
        ])
        assert sentiment["score"] > 0

        # 3. 评分
        scorer = MultiDimensionScorer(mock_config)
        score = scorer.score(analysis, sentiment_score=sentiment["score"])
        assert 0 <= score["total"] <= 100

        # 4. 报告格式
        assert score["grade"] in ("A+", "A", "B+", "B", "C+", "C", "D")
        assert len(score["suggestion"]) > 0
