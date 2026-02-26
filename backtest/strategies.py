#!/usr/bin/env python3
"""
回测策略库
基于 backtesting.py 的 Strategy 基类实现各种策略
"""

import logging

import numpy as np
import pandas as pd
from backtesting import Strategy
from backtesting.lib import crossover

logger = logging.getLogger(__name__)


# ================================================================
# 辅助函数（在策略 __init__ 中用 self.I() 包装）
# ================================================================

def _rsi(close: pd.Series, period: int = 14) -> np.ndarray:
    """RSI 指标（返回 ndarray）"""
    delta = pd.Series(close).diff()
    gain = delta.where(delta > 0, 0.0).rolling(window=period, min_periods=period).mean()
    loss = (-delta.where(delta < 0, 0.0)).rolling(window=period, min_periods=period).mean()
    rs = gain / loss.replace(0, np.nan)
    rsi = 100 - (100 / (1 + rs))
    return rsi.values


def _sma(close: pd.Series, period: int) -> np.ndarray:
    """简单移动平均"""
    return pd.Series(close).rolling(window=period).mean().values


def _ema(close: pd.Series, period: int) -> np.ndarray:
    """指数移动平均"""
    return pd.Series(close).ewm(span=period, adjust=False).mean().values


def _boll_upper(close: pd.Series, period: int = 20, nbdev: float = 2.0) -> np.ndarray:
    s = pd.Series(close)
    mid = s.rolling(window=period).mean()
    std = s.rolling(window=period).std()
    return (mid + nbdev * std).values


def _boll_lower(close: pd.Series, period: int = 20, nbdev: float = 2.0) -> np.ndarray:
    s = pd.Series(close)
    mid = s.rolling(window=period).mean()
    std = s.rolling(window=period).std()
    return (mid - nbdev * std).values


def _boll_middle(close: pd.Series, period: int = 20) -> np.ndarray:
    return pd.Series(close).rolling(window=period).mean().values


# ================================================================
# 策略实现
# ================================================================


class RSIStrategy(Strategy):
    """RSI 超买超卖策略

    - RSI < rsi_lower 买入
    - RSI > rsi_upper 卖出
    """
    rsi_period = 14
    rsi_lower = 30
    rsi_upper = 70

    def init(self):
        self.rsi = self.I(_rsi, self.data.Close, self.rsi_period, name="RSI")

    def next(self):
        if self.rsi[-1] < self.rsi_lower:
            if not self.position:
                self.buy()
        elif self.rsi[-1] > self.rsi_upper:
            if self.position:
                self.position.close()


class MACDStrategy(Strategy):
    """MACD 金叉死叉策略

    - DIF 上穿 DEA（金叉）买入
    - DIF 下穿 DEA（死叉）卖出
    """
    fast = 12
    slow = 26
    signal = 9

    def init(self):
        self.dif = self.I(_ema, self.data.Close, self.fast, name="EMA_fast") - \
                    self.I(_ema, self.data.Close, self.slow, name="EMA_slow")
        # 用 _ema 计算信号线需要 dif 序列；这里简化用 SMA 近似
        # backtesting.py 的 self.I 需要返回 ndarray
        close = pd.Series(self.data.Close)
        ema_f = close.ewm(span=self.fast, adjust=False).mean()
        ema_s = close.ewm(span=self.slow, adjust=False).mean()
        dif = ema_f - ema_s
        dea = dif.ewm(span=self.signal, adjust=False).mean()
        self.dif = self.I(lambda: dif.values, name="DIF")
        self.dea = self.I(lambda: dea.values, name="DEA")

    def next(self):
        if crossover(self.dif, self.dea):
            if not self.position:
                self.buy()
        elif crossover(self.dea, self.dif):
            if self.position:
                self.position.close()


class BollingerStrategy(Strategy):
    """布林带均值回归策略

    - 价格跌破下轨买入
    - 价格触及上轨卖出
    - 回到中轨可加仓/减仓
    """
    bb_period = 20
    bb_nbdev = 2.0

    def init(self):
        self.upper = self.I(
            _boll_upper, self.data.Close, self.bb_period, self.bb_nbdev, name="BB_Upper"
        )
        self.lower = self.I(
            _boll_lower, self.data.Close, self.bb_period, self.bb_nbdev, name="BB_Lower"
        )
        self.middle = self.I(
            _boll_middle, self.data.Close, self.bb_period, name="BB_Middle"
        )

    def next(self):
        price = self.data.Close[-1]
        if price < self.lower[-1]:
            if not self.position:
                self.buy()
        elif price > self.upper[-1]:
            if self.position:
                self.position.close()


class ComboStrategy(Strategy):
    """组合策略：RSI + MACD + 布林带

    综合三个信号，多数看多时买入
    """
    rsi_period = 14
    rsi_lower = 35
    rsi_upper = 65
    fast = 12
    slow = 26
    signal_period = 9
    bb_period = 20
    bb_nbdev = 2.0

    def init(self):
        self.rsi = self.I(_rsi, self.data.Close, self.rsi_period, name="RSI")

        close = pd.Series(self.data.Close)
        ema_f = close.ewm(span=self.fast, adjust=False).mean()
        ema_s = close.ewm(span=self.slow, adjust=False).mean()
        dif = ema_f - ema_s
        dea = dif.ewm(span=self.signal_period, adjust=False).mean()
        self.dif = self.I(lambda: dif.values, name="DIF")
        self.dea = self.I(lambda: dea.values, name="DEA")

        self.bb_lower = self.I(
            _boll_lower, self.data.Close, self.bb_period, self.bb_nbdev, name="BB_Lower"
        )
        self.bb_upper = self.I(
            _boll_upper, self.data.Close, self.bb_period, self.bb_nbdev, name="BB_Upper"
        )

    def next(self):
        buy_signals = 0
        sell_signals = 0

        # RSI 信号
        if self.rsi[-1] < self.rsi_lower:
            buy_signals += 1
        elif self.rsi[-1] > self.rsi_upper:
            sell_signals += 1

        # MACD 信号
        if len(self.dif) >= 2 and len(self.dea) >= 2:
            if self.dif[-2] < self.dea[-2] and self.dif[-1] > self.dea[-1]:
                buy_signals += 1
            elif self.dif[-2] > self.dea[-2] and self.dif[-1] < self.dea[-1]:
                sell_signals += 1

        # 布林带信号
        price = self.data.Close[-1]
        if price < self.bb_lower[-1]:
            buy_signals += 1
        elif price > self.bb_upper[-1]:
            sell_signals += 1

        # 决策
        if buy_signals >= 2 and not self.position:
            self.buy()
        elif sell_signals >= 2 and self.position:
            self.position.close()


# ================================================================
# 策略注册表
# ================================================================

STRATEGY_REGISTRY = {
    "rsi": RSIStrategy,
    "macd": MACDStrategy,
    "bollinger": BollingerStrategy,
    "combo": ComboStrategy,
}


def get_strategy(name: str) -> type:
    """根据名称获取策略类

    Args:
        name: 策略名 (rsi/macd/bollinger/combo)

    Returns:
        Strategy 子类

    Raises:
        ValueError: 未知策略名
    """
    name = name.lower().strip()
    if name not in STRATEGY_REGISTRY:
        raise ValueError(f"未知策略: {name}，可选: {list(STRATEGY_REGISTRY.keys())}")
    return STRATEGY_REGISTRY[name]
